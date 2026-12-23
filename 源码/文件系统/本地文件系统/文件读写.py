'不含 Cordis 的本地文件系统机制'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os,re,uuid,stat,codecs
from operator import attrgetter
from dataclasses import dataclass
from .. import 文件系统 as fs
from .win32 import Win32安全描述符工具
if 仅类型检查:
    from ..文件系统 import 文件系统目标

二进制采样字节=8192
上级分量=re.compile(r'(?:^|[\\/])\.\.(?:[\\/]|$)')
是普通文件模式=stat.S_ISREG
是目录模式=stat.S_ISDIR
是符号链接模式=stat.S_ISLNK

@dataclass(frozen=True)
class 本地目标:
    '''模块内部的已解析目标。
    路径是 realpath 结果，写盘和加锁都用它；展示是给人和错误消息看的原始拼写
    '''
    路径:str
    展示:str

    @classmethod
    def 从原始(类,目标:文件系统目标)->本地目标:
        '服务层目标进本层只转这一次'
        return 类(目标.目标键,目标.展示路径)

@dataclass(frozen=True)
class 文件状态:
    '一次 stat 的结果。版本由设备号、inode、大小、两个时间戳合成'
    版本:str
    权限:int
    类型:str
    大小:int

    def 转字典(自身)->dict:
        '服务层状态只有版本、类型与大小；权限留在本层供写回沿用'
        return {'version':自身.版本,'type':自身.类型,'size':自身.大小}

@dataclass(frozen=True)
class 目录条目:
    '目录的一个直接子项。断链或并发删除时版本和大小为空'
    名称:str
    类型:str
    目标:本地目标
    版本:str|None=None
    大小:int|None=None

@dataclass(frozen=True)
class 编辑读出:
    'LF 规范化后的正文，以及写回时要用的原行尾'
    内容:str
    行尾:str

class 错误判据工具:
    'OSError 子类到本层判据的映射。errno 数字不进业务代码'

    @staticmethod
    def 是否不存在(错误:Exception)->bool:
        'ENOENT。NotADirectoryError 也是 FileNotFoundError，父段不是目录要单独看'
        return isinstance(错误,FileNotFoundError) and not isinstance(错误,NotADirectoryError)

    @staticmethod
    def 是否已存在(错误:Exception)->bool:
        'EEXIST'
        return isinstance(错误,FileExistsError)

    @staticmethod
    def 是否非目录(错误:Exception)->bool:
        'ENOTDIR'
        return isinstance(错误,NotADirectoryError)

    @staticmethod
    def 是否权限(错误:Exception)->bool:
        'EACCES 或 EPERM。Python 把两者都收成 PermissionError'
        return isinstance(错误,PermissionError)

    @staticmethod
    def 消息(错误:object)->str:
        '异常优先用 message，否则用 str'
        if isinstance(错误,BaseException):
            消息=getattr(错误,'message',None)
            if 消息 is not None:
                return str(消息)
            return str(错误) or type(错误).__name__
        return str(错误)

class 行尾工具:
    'CRLF 与 LF 的互转。单独的 CR 不是行尾'

    @staticmethod
    def 规范(内容:str)->str:
        'CRLF 收成 LF。单独的 CR 不动'
        return 内容.replace('\r\n','\n')

    @staticmethod
    def 恢复(内容:str,行尾:str)->str:
        'LF 内容按读到的行尾写回。行尾为 LF 时原样返回'
        if 行尾=='LF':
            return 内容
        return '\r\n'.join(行尾工具.规范(内容).split('\n'))

class 目标解析工具:
    '请求路径的展示拼写，以及展开符号链接后的真实路径'

    @staticmethod
    def 展示路径(工作目录:str,路径:str)->str:
        '绝对展示拼写。Windows 一律 abspath；POSIX 上带 .. 的路径保留未归一的拼写'
        绝对=os.path.abspath(os.path.join(工作目录,路径))
        if os.name=='nt':
            return 绝对
        原始=路径 if os.path.isabs(路径) else os.path.abspath(工作目录)+os.sep+路径
        return 原始 if 上级分量.search(原始) is not None else 绝对

    @staticmethod
    def 解析(工作目录:str,路径:str)->本地目标:
        '''解析成 本地目标，符号链接已展开。
        realpath 默认 strict=False，缺失后缀留在最后存在的祖先之后。
        '''
        if len(路径.strip())==0:
            raise fs.路径不存在('路径必须是非空字符串')
        展示=目标解析工具.展示路径(工作目录,路径)
        try:
            return 本地目标(os.path.realpath(展示),展示)
        except OSError as 错误:
            if 错误判据工具.是否非目录(错误):
                raise fs.路径不存在(f'不能解析「{展示}」：上级路径不是目录') from 错误
            raise

class 状态读取工具:
    'stat 结果收成 文件状态，以及按名称顺序列举目录'

    @staticmethod
    def 取状态(绝对路径:str,跟随链接:bool)->object|None:
        'os.stat 或 os.lstat。不存在或父段不是目录时返回 None，其它错误照抛'
        try:
            return os.stat(绝对路径) if 跟随链接 else os.lstat(绝对路径)
        except OSError as 错误:
            if not 错误判据工具.是否不存在(错误) and not 错误判据工具.是否非目录(错误):
                raise
            return None

    @staticmethod
    def 版本号(信息:object)->str:
        '设备号、inode、大小、mtime、ctime 合成一个字符串。任一变化就是新版本'
        return f'{信息.st_dev}:{信息.st_ino}:{信息.st_size}:{信息.st_mtime_ns}:{信息.st_ctime_ns}'

    @staticmethod
    def 判定类型(信息:object)->str:
        '是 file、directory 还是 other'
        if 是普通文件模式(信息.st_mode):
            return 'file'
        if 是目录模式(信息.st_mode):
            return 'directory'
        return 'other'

    @staticmethod
    def 收成状态(信息:object)->文件状态:
        '把 os.stat_result 收成 文件状态。权限只留低 9 位'
        return 文件状态(状态读取工具.版本号(信息),信息.st_mode&0o777,状态读取工具.判定类型(信息),信息.st_size)

    @staticmethod
    def 状态(路径:str)->文件状态|None:
        '跟随链接取状态。路径不存在时为 None'
        信息=状态读取工具.取状态(路径,True)
        return None if 信息 is None else 状态读取工具.收成状态(信息)

    @staticmethod
    def 链接状态(路径:str)->文件状态|None:
        '不跟随最后一段符号链接。末段是链接时类型为 symlink'
        信息=状态读取工具.取状态(路径,False)
        if 信息 is None:
            return None
        类型='symlink' if 是符号链接模式(信息.st_mode) else 状态读取工具.判定类型(信息)
        return 文件状态(状态读取工具.版本号(信息),信息.st_mode&0o777,类型,信息.st_size)

    @staticmethod
    def 列举读写错误(展示路径:str,错误:Exception)->fs.文件系统错误:
        '把列举失败收成 路径不存在、权限不足 或 读写失败'
        if isinstance(错误,fs.文件系统错误):
            return 错误
        if 错误判据工具.是否不存在(错误) or 错误判据工具.是否非目录(错误):
            失败=fs.路径不存在(f'不能列出「{展示路径}」：不存在')
        elif 错误判据工具.是否权限(错误):
            失败=fs.权限不足(f'不能列出「{展示路径}」：没有权限')
        else:
            失败=fs.读写失败(f'不能列出「{展示路径}」：{错误判据工具.消息(错误)}')
        失败.__cause__=错误
        return 失败

    @staticmethod
    def 列目录(目标:本地目标)->list:
        '''按名称顺序列举直接子项。
        父路径已是 realpath，非符号链接直接拼接；scandir 也不必再 stat。
        '''
        展示=目标.展示
        路径=目标.路径
        try:
            信息=状态读取工具.状态(路径)
        except OSError as 错误:
            raise 状态读取工具.列举读写错误(展示,错误)
        if 信息 is None:
            raise fs.路径不存在(f'不能列出「{展示}」：不存在')
        if 信息.类型!='directory':
            raise fs.不是目录(f'不能列出「{展示}」：不是目录')
        try:
            目录项列表=list(os.scandir(路径))
        except OSError as 错误:
            raise 状态读取工具.列举读写错误(展示,错误)
        结果=[]
        for 目录项 in sorted(目录项列表,key=attrgetter('name')):
            try:
                子展示=目标解析工具.展示路径(展示,目录项.name)
                #符号链接要落成真实目标；其余项父路径已规范，直接拼接即可
                子路径=(
                    os.path.realpath(os.path.join(路径,目录项.name))
                    if 目录项.is_symlink()
                    else os.path.join(路径,目录项.name)
                )
                子目标=本地目标(子路径,子展示)
                try:
                    子信息=目录项.stat()
                except OSError as 错误:
                    #断链或并发删除：仍然列出这一项，只是没有版本和大小
                    if not 错误判据工具.是否不存在(错误) and not 错误判据工具.是否非目录(错误):
                        raise
                    结果.append(目录条目(目录项.name,'other',子目标))
                    continue
                类型=状态读取工具.判定类型(子信息)
                结果.append(目录条目(
                    目录项.name,
                    类型,
                    子目标,
                    状态读取工具.版本号(子信息),
                    子信息.st_size if 类型=='file' else None,
                ))
            except OSError as 错误:
                raise 状态读取工具.列举读写错误(目标解析工具.展示路径(展示,目录项.name),错误)
        return 结果

class 文本读取工具:
    '打开普通文件、严格 UTF-8 解码，以及整文件、流式与编辑读取'

    @staticmethod
    def 解码utf8(缓冲:bytes,动词:str,展示路径:str)->str:
        '整段按 UTF-8 解码。非法字节变成 不是文本'
        try:
            return bytes(缓冲).decode('utf-8')
        except UnicodeDecodeError as 解码错误:
            raise fs.不是文本(f'不能{动词}「{展示路径}」：不是合法的 UTF-8 文本') from 解码错误

    @staticmethod
    def 解码utf8流(解码器:object,块:bytes|None,动词:str,展示路径:str)->str:
        '喂一块或冲刷增量解码器。非法 UTF-8 变成 不是文本'
        try:
            if 块 is None:
                return 解码器.decode(b'',True)
            return 解码器.decode(块,False)
        except UnicodeDecodeError as 解码错误:
            raise fs.不是文本(f'不能{动词}「{展示路径}」：不是合法的 UTF-8 文本') from 解码错误

    @staticmethod
    def 打开普通文件(目标:本地目标,动词:str)->object:
        '打开普通文件供读。目录、不存在、非普通文件各自给对应错误码'
        try:
            文件=open(目标.路径,'rb')
        except FileNotFoundError as 打开错误:
            raise fs.路径不存在(f'不能{动词}「{目标.展示}」：不存在') from 打开错误
        except PermissionError as 打开错误:
            raise fs.权限不足(f'不能{动词}「{目标.展示}」：没有权限') from 打开错误
        except IsADirectoryError as 打开错误:
            raise fs.不是普通文件(f'不能{动词}「{目标.展示}」：不是普通文件') from 打开错误
        except OSError:
            raise
        if not 是普通文件模式(os.fstat(文件.fileno()).st_mode):
            文件.close()
            raise fs.不是普通文件(f'不能{动词}「{目标.展示}」：不是普通文件')
        return 文件

    @staticmethod
    def 为编辑读取(绝对路径:str,展示路径:str)->编辑读出:
        '拒绝二进制，返回 LF 正文和前 4096 个字符里占多数的行尾'
        with open(绝对路径,'rb') as 文件:
            缓冲=文件.read()
        if 0 in 缓冲:
            raise fs.不是文本(f'不能编辑「{展示路径}」：这是二进制文件')
        原始=文本读取工具.解码utf8(缓冲,'edit',展示路径)
        样=原始[:4096]
        crlf次数=样.count('\r\n')
        lf次数=样.count('\n')-crlf次数
        return 编辑读出(行尾工具.规范(原始),'CRLF' if crlf次数>lf次数 else 'LF')

    @staticmethod
    def 读取整文件文本(目标:本地目标)->str:
        '读普通 UTF-8 文本。前 8192 字节里有 NUL 则拒绝为二进制'
        with 文本读取工具.打开普通文件(目标,'read') as 文件:
            原始=文件.read()
        if 0 in 原始[:二进制采样字节]:
            raise fs.不是文本(f'不能读取「{目标.展示}」：这是二进制文件')
        return 文本读取工具.解码utf8(原始,'read',目标.展示)

    @staticmethod
    def 读取整文件字节(目标:本地目标,最大字节:int)->bytes:
        '读普通文件的原始字节。打开后先看 stat 大小拒绝超限，读取时再多看一字节'
        with 文本读取工具.打开普通文件(目标,'read') as 文件:
            大小=os.fstat(文件.fileno()).st_size
            if 大小>最大字节:
                raise fs.文件过大(f'不能读取「{目标.展示}」：{大小} 字节，超过 {最大字节} 字节上限')
            数据=文件.read(最大字节+1)
        if len(数据)>最大字节:
            raise fs.文件过大(f'不能读取「{目标.展示}」：内容超过 {最大字节} 字节上限')
        return 数据

    @staticmethod
    def 读取字节范围(目标:本地目标,偏移:int,长度:int)->bytes:
        '读普通文件指定偏移和长度的字节；越过末尾时返回较短的数据'
        with 文本读取工具.打开普通文件(目标,'read') as 文件:
            文件.seek(偏移)
            return 文件.read(长度)

    @staticmethod
    def 流整文件文本(目标:本地目标):
        '按块解码整个普通 UTF-8 文件。二进制拒绝和非法 UTF-8 与整文件读取相同'
        解码器=codecs.getincrementaldecoder('utf-8')('strict')
        采样字节=0
        with 文本读取工具.打开普通文件(目标,'read') as 文件:
            while True:
                块=文件.read(64*1024)
                if len(块)==0:
                    break
                if 采样字节<二进制采样字节:
                    采样=块[:min(len(块),二进制采样字节-采样字节)]
                    if 0 in 采样:
                        raise fs.不是文本(f'不能读取「{目标.展示}」：这是二进制文件')
                    采样字节+=len(采样)
                yield 文本读取工具.解码utf8流(解码器,块,'read',目标.展示)
            yield 文本读取工具.解码utf8流(解码器,None,'read',目标.展示)

    @staticmethod
    def 为diff读取文本(绝对路径:str,最大字节:int)->str|None:
        '能当 diff 基准才返回 LF 文本。二进制、非法 UTF-8、达到字节上限或读失败时返回 None'
        try:
            with open(绝对路径,'rb') as 文件:
                信息=os.fstat(文件.fileno())#用打开后的句柄，避免 stat 与读之间被换掉
                if not 是普通文件模式(信息.st_mode) or 信息.st_size>=最大字节:
                    return None
                基准=文件.read(最大字节)
        except OSError:
            return None
        if len(基准)!=信息.st_size or 0 in 基准:#读到的大小与 stat 不符说明文件正在被改
            return None
        try:
            return 行尾工具.规范(基准.decode('utf-8'))
        except UnicodeDecodeError:
            return None

class 原子写入工具:
    '同目录临时文件写完并同步后，一次换到目标路径'

    @staticmethod
    def 受守卫创建失败(错误:OSError,绝对路径:str,展示路径:str):
        '''os.link 因目标已存在而失败时选择错误码。
        普通文件报 尚未观察，其它类型报 不是普通文件；目标已消失则按原始错误报。
        '''
        try:
            发布状态=os.lstat(绝对路径)
        except OSError as 元数据错误:
            if not 错误判据工具.是否不存在(元数据错误) and not 错误判据工具.是否非目录(元数据错误):
                raise fs.读写失败(f'不能写入「{展示路径}」：{错误判据工具.消息(元数据错误)}') from 元数据错误
            发布状态=None
        if 发布状态 is not None and not 是普通文件模式(发布状态.st_mode):
            raise fs.不是普通文件(f'不能写入「{展示路径}」：不是普通文件') from 错误
        if 发布状态 is not None or 错误判据工具.是否已存在(错误):
            raise fs.尚未观察(f'尚未读取「{展示路径}」，不能覆盖已有文件') from 错误
        raise fs.读写失败(f'不能写入「{展示路径}」：{错误判据工具.消息(错误)}') from 错误

    @staticmethod
    def 原子写文件(绝对路径:str,内容:str,模式:int|None,创建展示路径:str|None=None):
        '''换上之后读者只看到完整旧文件或完整新文件。
        给出创建展示路径时用 os.link，目标已存在则失败。
        '''
        #同目录临时文件先写完并 fsync，再换到目标路径
        os.makedirs(os.path.dirname(绝对路径),exist_ok=True)
        临时=绝对路径+'.'+uuid.uuid4().hex+'.tmp'
        try:
            描述符=os.open(临时,os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0),0o600)
            try:
                if os.name=='nt' and 模式 is not None and os.path.exists(绝对路径):
                    Win32安全描述符工具.复制文件Dacl(绝对路径,临时)
                数据=内容.encode('utf-8')
                写入字节=0
                while 写入字节<len(数据):
                    写入字节+=os.write(描述符,数据[写入字节:])
                os.fsync(描述符)
            finally:
                os.close(描述符)
            if 模式 is not None:
                os.chmod(临时,模式)
            if 创建展示路径 is not None:
                try:
                    os.link(临时,绝对路径)
                except OSError as 错误:
                    原子写入工具.受守卫创建失败(错误,绝对路径,创建展示路径)
            elif os.name=='nt' and 模式 is not None:
                Win32安全描述符工具.替换文件(绝对路径,临时)
            else:
                os.replace(临时,绝对路径)
        finally:
            try:
                os.unlink(临时)#搬走后这里是 ENOENT，忽略
            except OSError:
                pass

class 编辑工具:
    'LF 正文上的字面量替换'

    @staticmethod
    def 应用字面量编辑(内容:str,旧串:str,新串:str,全部替换:bool,展示路径:str)->str:
        '空查找或找不到抛 编辑未找到。多于一处且未要求全换时抛 编辑不唯一'
        旧规范=行尾工具.规范(旧串)
        if len(旧规范)==0:
            raise fs.编辑未找到('old_string 必须是非空字符串')
        新规范=行尾工具.规范(新串)
        次数=内容.count(旧规范)#count 一次扫完，不再另写循环数
        if 次数==0:
            raise fs.编辑未找到(f'在「{展示路径}」里找不到 old_string')
        if not 全部替换 and 次数>1:
            raise fs.编辑不唯一(f'old_string 在「{展示路径}」里匹配了 {次数} 处。请写得更具体，或把 replace_all 设为 true')
        return 内容.replace(旧规范,新规范) if 全部替换 else 内容.replace(旧规范,新规范,1)
