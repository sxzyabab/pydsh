'''跨进程写锁与同目录原子发布。锁文件是目标名加 .lock，争用方只等待，不删别人的锁。发布先写同目录独占临时文件，再改名盖到目标上；耐久程度由调用方在每次发布时点明'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,errno,time,secrets
lazy from ...工具.值 import 解析数据类,字段
lazy from . import 异常
lazy from .异常 import 原子写入错误,守卫创建失败#原子发布或写锁失败
__all__=[
    '耐久档_完整','耐久档_同步文件','耐久档_同步目录',
    '原子发布工具','原子替换工具','写锁工具','原子写入错误','守卫创建失败',
]

#耐久档是发布协议的一部分，不是部署可调项：调用方在每次发布时点明要哪一档，之后整改才有落点
耐久档_完整='完整'#改名成功即返回。读者只看到完整旧文件或完整新文件，崩在盘上可能丢新内容
耐久档_同步文件='同步文件'#临时文件写完 fsync 再改名。崩在改名之后新内容在盘上，崩在之前目标仍是旧内容
耐久档_同步目录='同步目录'#再同步父目录，改名这个目录项本身也落到盘上

#写锁协议常量。这些是跨进程写协议的健壮性不变量，不是部署可调项：争用通常在重试期限内解决，过期则让争用方失败，而不猜测现有锁是否仍有所有者。
锁重试初始毫秒=20
锁重试上限毫秒=200
锁超时毫秒=2000
视窗瞬时改名错误码=frozenset({'EACCES','EBUSY','EPERM'})
视窗改名重试初始毫秒=20
视窗改名重试上限毫秒=200
视窗改名重试次数=8

class 原子发布工具:
    '同目录临时文件写完后改名到目标。耐久程度、守卫创建与权限位都由调用方在调用处点明'

    @staticmethod
    def 同步目录(路径:str):
        '把目录项改动落到盘上。Windows 打不开目录做 fsync，这一步跳过'
        if os.name=='nt':
            return
        标志=os.O_RDONLY
        if hasattr(os,'O_DIRECTORY'):
            标志|=os.O_DIRECTORY
        描述符=os.open(路径,标志)
        try:
            os.fsync(描述符)
        finally:
            os.close(描述符)

    @staticmethod
    def 发布(路径:str,内容:object,耐久:str,创建若不存:bool=False,权限模式:int|None=None):
        '''把内容原子地发布到路径，父目录不存在时创建。

        临时文件建在同一目录，改名因此留在同一文件系统上，读者只看到完整旧文件或完整新文件。
        创建若不存为真时用硬链接发布，目标已存在则失败，不会盖掉别人刚写的文件。
        权限模式打在新临时 inode 上并随改名带走，替换更宽权限的既有文件时无需再 chmod。
        失败一律抛出：守卫创建发现目标已存在时抛 守卫创建失败，原始 OSError 挂在 __cause__ 上；
        写盘或改名失败先删掉临时文件再抛出原错误，删临时文件本身的失败被吞掉
        '''
        父目录=os.path.dirname(路径) or '.'
        os.makedirs(父目录,exist_ok=True)
        数据=内容.encode('utf-8') if isinstance(内容,str) else bytes(内容)
        临时=os.path.join(父目录,'.'+secrets.token_hex(8)+'.tmp')
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
        if os.name=='nt':
            标志|=os.O_BINARY#避免把文本里的换行写成 CRLF
        try:
            if 权限模式 is None:
                描述符=os.open(临时,标志)
            else:
                描述符=os.open(临时,标志,权限模式)
            try:
                已写字节=0
                while 已写字节<len(数据):
                    已写字节+=os.write(描述符,数据[已写字节:])
                if 耐久!=耐久档_完整:
                    os.fsync(描述符)
            finally:
                os.close(描述符)
            if 创建若不存:
                try:
                    os.link(临时,路径)
                except OSError as 错误:
                    raise 守卫创建失败(f'原子发布: 目标已存在，不能按创建语义发布 {路径}') from 错误
            else:
                原子替换工具.原子改名临时(临时,路径)
        finally:
            try:
                os.unlink(临时)
            except OSError:
                pass#临时可能没建出来，或已被改名搬走；只有这类删失败能到这里
        if 耐久==耐久档_同步目录:
            原子发布工具.同步目录(父目录)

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
    def 原子写文件(文件名:str,内容:str):
        '''一步原子替换 `文件名` 为 `内容`，并创建父目录。

        这是不 fsync 的那一档：读者只看到完整旧文件或完整新文件，崩溃可能丢新内容。
        需要耐久时直接调 `原子发布工具.发布` 并点明档位。

        成功返回 None。失败一律抛出，不返回失败值
        '''
        原子发布工具.发布(文件名,内容,耐久档_完整)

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
        锁是 `wx` 创建的兄弟（`<文件名>.lock`）；与 `原子发布工具.发布` 基于改名的提交配对后，读者保持无锁，只有写方争用。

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
                描述符=os.open(锁路径,标志)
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
