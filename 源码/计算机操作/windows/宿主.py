'从本机 Windows 或 WSL 控制 Windows 桌面'
from __future__ import annotations
import hashlib,json,os
from ...工具.原生命令 import 是否视窗子系统
from ..cua import 原生错误
from ...子进程.子进程 import 启动规格,三路输入输出,收集模式
__all__=['视窗宿主','准备视窗子系统','留存视窗辅助']

def 视窗宿主(平台:str|None=None)->str:
    '普通 Linux 没有 Windows 桌面，直接拒绝'
    实际=os.name if 平台 is None else 平台
    if 实际=='nt' or 平台=='win32':
        return 'windows'
    if 是否视窗子系统():
        return 'wsl'
    raise 原生错误('Windows 计算机操作需要原生 Windows 或 WSL；普通 Linux 不支持')

def 跑命令(规格:dict,参数:list)->str:
    '有界地跑一条 Windows 互操作命令，非零退出即失败'
    句柄=规格['subprocess'].启动(启动规格(
        tuple(参数),
        os.getcwd(),
        三路输入输出('ignore',收集模式(8192),收集模式(8192)),
        规格['graceMs'],
    ))
    try:
        句柄.完成.wait()
        结局=句柄.退出事实[0]
        if 结局.退出码!=0 or 结局.信号 is not None:
            文本=''
            if 句柄.收集 is not None and 句柄.收集.标准错误 is not None:
                文本=句柄.收集.标准错误.自偏移读取(0).文本 or ''
            raise 原生错误('Windows 互操作失败：'+(文本 or str(结局.退出码)))
        if 句柄.收集 is None or 句柄.收集.标准输出 is None:
            return ''
        return (句柄.收集.标准输出.自偏移读取(0).文本 or '').strip()
    finally:
        句柄.终止()
        if 句柄.等待退出() is False:
            raise 原生错误('Windows 准备进程没有退出')

def 准备视窗子系统(规格:dict)->dict:
    '确认 WSL 能启动 Windows 程序，并解析 Windows 架构和缓存目录'
    脚本="[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); @{ architecture = [Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToLowerInvariant(); cache = [IO.Path]::Combine([Environment]::GetFolderPath('LocalApplicationData'), 'DeepSeekHarness', 'cua') } | ConvertTo-Json -Compress"
    try:
        输出=跑命令(规格,[规格['powershellPath'],'-NoProfile','-NonInteractive','-Command',脚本])
        结果=json.loads(输出)
        if not isinstance(结果,dict) or 结果.get('architecture') not in ('x64','arm64') or not isinstance(结果.get('cache'),str):
            raise 原生错误('Windows 互操作返回了意外的架构数据')
        缓存=跑命令(规格,['wslpath','-u',结果['cache']])
        if not 缓存.startswith('/'):
            raise 原生错误('wslpath 没有返回绝对缓存目录')
        return {'architecture':结果['architecture'],'cacheDirectory':缓存}
    except 原生错误:
        raise
    except Exception as 错误:
        raise 原生错误('WSL 无法准备 Windows 计算机操作；请检查 Windows 互操作和 windowsPowerShellPath',错误)

def 原子写字节(文件名:str,内容:bytes):
    '原子写文件只接受文本。这里写辅助程序的字节'
    父目录=os.path.dirname(文件名) or '.'
    os.makedirs(父目录,exist_ok=True)
    临时=文件名+'.'+os.urandom(6).hex()+'.tmp'
    已建=False
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
        if os.name=='nt':
            标志|=os.O_BINARY
        描述符=os.open(临时,标志,0o755)
        已建=True
        视图=内容
        while len(视图)>0:
            写出=os.write(描述符,视图)
            视图=视图[写出:]
        os.close(描述符)
        os.replace(临时,文件名)
        已建=False
    finally:
        if 已建:
            try:
                os.close(描述符)
            except OSError:
                pass
            try:
                os.unlink(临时)
            except OSError:
                pass

def 留存视窗辅助(辅助路径:str,缓存目录:str)->str:
    '把辅助程序按内容摘要留在 Windows 文件系统上，资源管理器才能拉起共享服务'
    文件=open(辅助路径,'rb')
    try:
        字节=文件.read()
    finally:
        文件.close()
    摘要=hashlib.sha256(字节).hexdigest()
    留下=os.path.join(缓存目录,摘要,'dsh-cua-windows.exe')
    os.makedirs(os.path.dirname(留下),exist_ok=True)
    已有=None
    try:
        旧=open(留下,'rb')
        try:
            已有=旧.read()
        finally:
            旧.close()
    except FileNotFoundError:
        已有=None
    if 已有 is not None and 已有!=字节:
        raise 原生错误('缓存的 Windows 辅助程序与其可执行文件摘要不一致')
    if 已有 is None:
        原子写字节(留下,字节)
    return 留下
