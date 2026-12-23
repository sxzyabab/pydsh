'''跨进程写锁与同目录原子替换。锁文件是目标名加 .lock，争用方只等待，不删别人的锁。视窗指 Windows 上对瞬时改名失败的有界重试'''
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,errno,time,secrets
from ...工具.值 import 解析数据类,字段
from ...基础设施.通用工具 import 私有目录模式
from . import 异常
from .异常 import 原子写入错误#原子写入或写锁失败
__all__=[
    '原子替换工具','写锁工具','原子写入错误',
]

#写锁协议常量。这些是跨进程写协议的健壮性不变量，不是部署可调项：争用通常在重试期限内解决，过期则让争用方失败，而不猜测现有锁是否仍有所有者。
锁重试初始毫秒=20
锁重试上限毫秒=200
锁超时毫秒=2000
视窗瞬时改名错误码=frozenset({'EACCES','EBUSY','EPERM'})
视窗改名重试初始毫秒=20
视窗改名重试上限毫秒=200
视窗改名重试次数=8

@解析数据类(错误=ValueError)
class 写入选项:
    '''一次原子替换的权限位。
    `权限模式` 打在新临时 inode 上并随改名带走，受进程 umask 约束；
    `目录模式` 只作用于本调用创建的父目录，已有目录保留自己的 mode，为空时用 mkdir 默认值'''
    权限模式:int=字段(键名='mode')
    目录模式:int|None=字段(键名='dirMode',默认值=None)

    @classmethod
    def 从原始(类,选项:dict)->写入选项:
        '从调用方交来的字典收成选项。`mode` 必填，缺了抛 KeyError；没有 `dirMode` 键表示用 mkdir 默认值，多余键不读'
        return 类.解析({
            'mode':选项['mode'],
            'dirMode':选项['dirMode'] if 'dirMode' in 选项 else None,
        })

@解析数据类(错误=ValueError)
class 锁选项:
    '等待写锁的预算。`等待毫秒` 是争用方放弃之前愿意等多久'
    等待毫秒:float=字段(键名='waitMs',默认值=锁超时毫秒)

    @classmethod
    def 从原始(类,选项:dict|None)->锁选项:
        '从调用方交来的字典收成选项；选项整体为空或没有 `waitMs` 键时用协议默认值，多余键不读'
        if 选项 is None or 'waitMs' not in 选项:
            return 类()
        return 类.解析({'waitMs':选项['waitMs']})

class 原子替换工具:
    '目标路径的原子替换：先写同目录随机后缀临时文件，再改名盖到目标上。崩溃耐久性（fsync）不在范围内'
    @staticmethod
    def 是否视窗瞬时改名错误(错误:object)->bool:
        '是否 Windows 报告对原子替换的瞬时干扰'
        if os.name!='nt':
            return False
        if not isinstance(错误,OSError):
            return False
        错误码名=errno.errorcode.get(错误.errno)
        return 错误码名 in 视窗瞬时改名错误码

    @staticmethod
    def 原子改名临时(临时:str,文件名:str):
        '''把临时文件改名到目标路径，成功返回 None。
        Windows 对瞬时 `EACCES`、`EBUSY`、`EPERM` 按指数退避重试有限次；
        非瞬时错误当场原样抛出，重试次数用尽后抛出最后一次错误'''
        间隔=视窗改名重试初始毫秒
        重试=0
        while True:
            try:
                os.replace(临时,文件名)
                return
            except OSError as 错误:
                if not 原子替换工具.是否视窗瞬时改名错误(错误):
                    raise 错误
                if 重试>=视窗改名重试次数:
                    raise 错误
            time.sleep(间隔/1000.0)
            间隔=min(间隔*2,视窗改名重试上限毫秒)
            重试+=1

    @staticmethod
    def 原子写文件(文件名:str,内容:str,选项:dict):
        """一步原子替换 `文件名` 为 `内容`，并创建父目录。

        选项是包外交来的字典，入口按 `写入选项` 收一次：
        - `mode`：打在新临时 inode 上并随改名带走的权限位（受进程 umask 约束）；必填。
        - `dirMode`：本调用所创建父目录的权限位（受 umask 约束；已有目录保留其 mode）。省略则用 mkdir 默认值——树里存放用户私有数据时传 `0o700`。Windows 上不把 mode 交给 mkdir（受保护的 0o700 DACL 会锁死提权进程创建目录的交互用户），改走继承的 ACL。

        内容先写入以独占创建（`wx`）打开的随机后缀兄弟：打开拒绝跟随种在临时路径上的符号链接，新 inode 带着 `mode` 穿过改名，因此替换权限更宽的文件时无需 chmod 竞态即可收窄。改名也会替换作为符号链接的目标本身，而不是写穿到其指向对象；同目录兄弟使改名留在同一文件系统。Windows 替换对瞬时 `EACCES`、`EBUSY` 和 `EPERM` 在有界间隔内重试。

        成功返回 None。失败一律抛出，不返回失败值：选项缺 `mode` 在动文件系统之前抛 KeyError；写盘或改名失败先删掉临时文件再抛出原错误，删临时文件本身的失败被吞掉（临时可能未建成或已被改名搬走），不掩盖原错误
        """
        写入=写入选项.从原始(选项)
        父目录=os.path.dirname(文件名) or '.'#无目录分量时与 Node path.dirname 一样落到 '.'
        目录模式=写入.目录模式
        if 目录模式 is None or 私有目录模式() is None:#Windows 上不传 mode：0o700 会落成锁死用户的受保护 DACL
            os.makedirs(父目录,exist_ok=True)
        else:
            os.makedirs(父目录,mode=目录模式,exist_ok=True)
        临时=文件名+'.'+secrets.token_hex(6)+'.tmp'
        临时已建=False
        try:
            标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
            if os.name=='nt':
                标志|=os.O_BINARY
            描述符=os.open(临时,标志,写入.权限模式)
            临时已建=True
            try:
                os.write(描述符,内容.encode('utf-8'))
            finally:
                os.close(描述符)
            原子替换工具.原子改名临时(临时,文件名)
            临时已建=False
        finally:
            if 临时已建:
                try:
                    os.unlink(临时)
                except OSError:
                    pass#临时可能未建成或已搬走；只有这类删失败能到这里

class 写锁工具:
    '目标文件的跨进程写锁：锁是目标名加 .lock 的兄弟，争用方只等待，从不删别人的锁'
    @staticmethod
    def 是否已存在(错误:object)->bool:
        '独占创建是否因路径已存在而失败'
        return isinstance(错误,OSError) and 错误.errno==errno.EEXIST

    @staticmethod
    def 是否锁争用(错误:object,锁路径:str)->bool:
        '独占创建是否因已有锁而失败；EPERM 仅在锁路径存在时算争用'
        if 写锁工具.是否已存在(错误):
            return True
        if not isinstance(错误,OSError) or errno.errorcode.get(错误.errno)!='EPERM':
            return False
        try:
            os.lstat(锁路径)
            return True
        except OSError:
            return False

    @staticmethod
    def 带文件锁(文件名:str,操作:可调用,选项:dict|None=None)->object:
        """围绕一次操作为 `文件名` 持有跨进程写锁。
        锁是 `wx` 创建的兄弟（`<文件名>.lock`）；与 `原子写文件` 基于改名的提交配对后，读者保持无锁，只有写方争用。
        `EEXIST` 直接是争用；`EPERM` 仅在新鲜 lstat 确认锁路径存在时才是争用。
        Windows 对一次未确认的 EPERM 再试。
        争用按指数退避，截止后以超时错误失败。
        争用方从不删除已有锁。
        父目录必须已存在。

        选项是包外交来的字典，入口按 `锁选项` 收一次：`waitMs` 是等待上限，省略则用 `锁超时毫秒`。

        成功返回 `操作()` 的返回值。失败一律抛出：等不到锁抛 `原子写入错误`，其它独占创建错误原样抛出，`操作` 自己的异常原样穿透。锁文件在 `finally` 里删除，删除失败被吞掉（锁可能已被运维清掉），不掩盖 `操作` 的结果或异常
        """
        等待=锁选项.从原始(选项)
        锁路径=文件名+'.lock'
        截止=time.time()*1000.0+等待.等待毫秒
        间隔=锁重试初始毫秒
        已重试未确认权限=False
        while True:
            try:
                标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
                if os.name=='nt':
                    标志|=os.O_BINARY
                描述符=os.open(锁路径,标志,0o600)
                try:
                    os.write(描述符,(str(os.getpid())+'\n').encode('utf-8'))
                finally:
                    os.close(描述符)
                break
            except OSError as 错误:
                if not 写锁工具.是否锁争用(错误,锁路径):
                    if os.name!='nt' or errno.errorcode.get(错误.errno)!='EPERM' or 已重试未确认权限:
                        raise 错误
                    已重试未确认权限=True
            if time.time()*1000.0>=截止:
                raise 原子写入错误('原子写入: 等待写锁超时')
            time.sleep(间隔/1000.0)
            间隔=min(间隔*2,锁重试上限毫秒)
        try:
            return 操作()
        finally:
            try:
                os.unlink(锁路径)
            except OSError:
                pass#锁文件可能已被运维清掉；只有这类删失败能到这里
