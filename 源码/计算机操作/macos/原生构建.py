'源码检出时准备原生可执行文件，已安装包则直接使用现成文件'
from __future__ import annotations
import hashlib,json,os,threading
from ...工具.线程调度 import 线程调度器
from ...工具.原子写入 import 写锁工具
from ...子进程.子进程 import 启动规格,三路输入输出,收集模式
__all__=['原生架构','本机原生架构','原生可执行路径','是否源码包','构建原生可执行文件','准备原生可执行文件']

原生架构=str#arm64 或 x64

def 本机原生架构(平台:str,架构:str)->str:
    '只接受 darwin 上的 arm64 与 x64'
    if 平台!='darwin' or (架构!='arm64' and 架构!='x64'):
        raise RuntimeError('计算机操作目前需要 Apple 芯片或 Intel 上的 macOS。Windows 支持仍在开发中')
    return 架构

def 原生可执行路径(包根:str,架构:str)->str:
    '这个包拥有的平台可执行文件'
    return os.path.join(包根,'native','bin','darwin-'+架构,'dsh-cua-native')

def 判断源码包(包根:str)->bool:
    '仓库根的包名必须是 @deepseek-ai/dsh-root，且包路径落在 experimental/cua-macos'
    绝对=os.path.abspath(包根)
    根=os.path.abspath(os.path.join(绝对,'..','..','..'))#仓库根
    if os.path.join(根,'packages','experimental','cua-macos')!=绝对:
        return False
    try:
        文件=open(os.path.join(根,'package.json'),encoding='utf-8')
        try:
            清单=json.loads(文件.read())
        finally:
            文件.close()
    except FileNotFoundError:
        return False
    return isinstance(清单,dict) and 清单.get('name')=='@deepseek-ai/dsh-root'

def 是否源码包(包根:str)->bool:
    '源码包才构建，已安装包直接使用现成文件'
    return 判断源码包(包根)

def 原子写字节(文件名:str,内容:bytes,权限:int):
    '用独占临时文件替换目标。内容是字节'
    父目录=os.path.dirname(文件名) or '.'
    os.makedirs(父目录,exist_ok=True)
    临时=文件名+'.'+os.urandom(6).hex()+'.tmp'#同目录临时文件
    已建=False
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
        if os.name=='nt':#Windows 二进制
            标志|=os.O_BINARY
        描述符=os.open(临时,标志,权限)#权限打在新文件上
        已建=True
        try:
            视图=内容
            while len(视图)>0:
                写出=os.write(描述符,视图)
                视图=视图[写出:]
        finally:
            os.close(描述符)
        os.replace(临时,文件名)
        已建=False#已经搬走
    finally:
        if 已建:
            try:
                os.unlink(临时)
            except OSError:#可能已经没了
                pass

def 读取现存字节(路径:str)->bytes|None:
    '没有文件时返回空。其他错误原样抛出'
    try:
        文件=open(路径,'rb')
        try:
            return 文件.read()
        finally:
            文件.close()
    except FileNotFoundError:
        return None

def 可执行(路径:str)->str:
    '文件必须存在并且可执行'
    描述符=os.open(路径,os.O_RDONLY)#不存在会抛
    os.close(描述符)
    if not os.access(路径,os.X_OK):
        raise PermissionError('计算机操作的原生可执行文件没有执行权限')#不把路径写进说明
    return 路径

def 编译原生(规格:dict,可执行:str)->str:
    '调用 swift build，并把产物按内容摘要留一份不可变副本。墙钟到点只记下超时，等进程自己结束后抛超时'
    原生根=os.path.join(规格['packageRoot'],'native')
    暂存=os.path.join(原生根,'.build','runtime-'+规格['architecture'])
    架构='x86_64' if 规格['architecture']=='x64' else 'arm64'#swift 的架构名
    超时了=None
    已收尾=False
    def 到期():
        '墙钟到点只记下超时'
        nonlocal 超时了
        if 已收尾:#已经拿到结局
            return
        if 超时了 is None:
            超时了=TimeoutError('The operation was aborted due to timeout')
    定时=线程调度器.排期(规格['timeoutMs'],到期)

    #进程写出退出事实之后才抛墙钟超时，并等到整棵进程树结束
    try:
        句柄=规格['subprocess'].启动(启动规格(
            ('/usr/bin/xcrun','swift','build','--package-path',原生根,'--scratch-path',暂存,'--configuration','release','--product','dsh-cua-native','--arch',架构),
            规格['packageRoot'],
            三路输入输出('ignore',收集模式(65536),收集模式(65536)),
            规格['graceMs'],
        ))
        try:
            句柄.完成.wait()
            结局=句柄.退出事实[0]
            已收尾=True
            if 超时了 is not None:
                raise 超时了
            if 结局.退出码!=0 or 结局.信号 is not None:
                诊断=''
                if 句柄.收集 is not None:
                    if 句柄.收集.标准输出 is not None:
                        诊断+=句柄.收集.标准输出.自偏移读取(0).文本 or ''
                    if 句柄.收集.标准错误 is not None:
                        诊断+=句柄.收集.标准错误.自偏移读取(0).文本 or ''
                raise RuntimeError('计算机操作原生准备失败（'+str(结局.退出码)+'，'+str(结局.信号)+'）：'+诊断)
        finally:
            句柄.等待退出()

        #与已有副本字节相同则不写，摘要对不上内容则拒绝
        建成=读取现存字节(os.path.join(暂存,'release','dsh-cua-native'))
        if 建成 is None:
            raise RuntimeError('计算机操作原生准备失败（None，None）：')
        先前=读取现存字节(可执行)
        if 先前!=建成:
            原子写字节(可执行,建成,0o755)#可执行位
        摘要=hashlib.sha256(建成).hexdigest()
        运行时=os.path.join(原生根,'.build','prepared',规格['architecture'],摘要,'dsh-cua-native')
        os.makedirs(os.path.dirname(运行时),exist_ok=True)
        留存=读取现存字节(运行时)
        if 留存 is not None and 留存!=建成:
            raise RuntimeError('计算机操作保留的可执行文件与其内容摘要不一致')
        if 留存 is None:
            原子写字节(运行时,建成,0o755)
        return 可执行检查(运行时)
    finally:
        定时()

def 可执行检查(路径:str)->str:
    '确认留存文件可执行后返回它'
    return 可执行(路径)

def 同步构建(规格:dict)->str:
    '在文件锁里编译。墙钟到点只记下超时，等构建进程自己结束'
    可执行=原生可执行路径(规格['packageRoot'],规格['architecture'])
    os.makedirs(os.path.dirname(可执行),exist_ok=True)
    def 锁内()->str:
        '拿到文件锁之后才编译'
        return 编译原生(规格,可执行)
    return 写锁工具.带文件锁(可执行,锁内,{'waitMs':规格['timeoutMs']})#跨进程锁

def 构建原生可执行文件(规格:dict)->str:
    '编译并留下按内容寻址的运行副本'
    return 同步构建(规格)

def 同步准备(规格:dict)->str:
    '源码包才构建'
    if 判断源码包(规格['packageRoot']):
        return 同步构建(规格)
    可执行=原生可执行路径(规格['packageRoot'],规格['architecture'])
    可执行检查(可执行)
    return 可执行

def 准备原生可执行文件(规格:dict)->str:
    '源码包才构建，已安装包直接使用现成文件'
    return 同步准备(规格)
