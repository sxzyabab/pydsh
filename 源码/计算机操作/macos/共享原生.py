'每个智能体一条到每用户原生截图进程的字节连接'
from __future__ import annotations
import hashlib,json,os,select,socket,stat,threading,time
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...工具.线程调度 import 线程调度器
from ..cua import 字节流
from ...子进程.子进程 import 启动规格,三路输入输出,收集模式
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..cua import 原生运行配置

__all__=['创建共享原生通道']

握手字节上限=8192

class 传输错误(Exception):
    '连不上共享辅助进程。种类看类型，消息由抛出处写完整'
    def __init__(自身,消息:str,原因:object=None):
        '原因是异常时挂上 Python 异常链'
        super().__init__(消息)
        自身.message=消息
        自身.cause=原因
        if isinstance(原因,BaseException):
            自身.__cause__=原因

class 传输提前结束(传输错误):
    '握手前套接字就结束。连接还没准入时可以再试'

class 传输帧拒绝(传输错误):
    '握手错误帧。code 是帧上的原码，进程内不拿它做分支'
    def __init__(自身,码:str,消息:str):
        '码保持帧里的字符串'
        super().__init__(消息)
        自身.code=码

def 作为错误(错误:object)->Exception:
    '不是异常的失败也收成连接错误'
    if isinstance(错误,Exception):
        return 错误
    return 传输错误('原生连接失败',错误)

def 从传输拒绝(码:str,消息:str)->Exception:
    '握手错误帧的码只在这里变成类型。系统错误用对应的 OSError 子类，提前结束单独成类'
    if 码=='NATIVE_EOF':
        return 传输提前结束(消息)
    if 码=='ENOENT':
        return FileNotFoundError(消息)
    if 码=='ECONNREFUSED':
        return ConnectionRefusedError(消息)
    if 码=='ECONNRESET':
        return ConnectionResetError(消息)
    return 传输帧拒绝(码,消息)

def 可重试(错误:object)->bool:
    '套接字还没出现、还没监听、被对端重置，或握手前就结束。这些在准入前再试'
    return isinstance(错误,(FileNotFoundError,ConnectionRefusedError,ConnectionResetError,传输提前结束))

def 当前用户编号()->int:
    'Windows 上与 Node 一样用 -1'
    用户编号函数=getattr(os,'getuid',None)#POSIX
    if 用户编号函数 is None:
        return -1
    return 用户编号函数()

def 是正整数(数值:object)->bool:
    '进程号必须是正整数'
    return isinstance(数值,int) and not isinstance(数值,bool) and 数值>0

def 解析就绪(握手值:object,运行时键:str)->dict:
    '握手成功必须是 protocol 1，并且运行时身份一致'
    if not isinstance(握手值,dict) or set(握手值)!={'type','protocol','runtimeKey','pid','instanceId'}:
        raise 传输错误('原生辅助进程拒绝了握手，或返回的握手无效')
    if 握手值['type']!='ready' or 握手值['protocol']!=1 or not isinstance(握手值['runtimeKey'],str):
        raise 传输错误('原生辅助进程拒绝了握手，或返回的握手无效')
    if not 是正整数(握手值['pid']) or not isinstance(握手值['instanceId'],str) or len(握手值['instanceId'])<1:
        raise 传输错误('原生辅助进程拒绝了握手，或返回的握手无效')
    if 握手值['runtimeKey']!=运行时键:
        raise 传输错误('原生握手返回了另一个运行时身份')
    return 握手值

def 解析拒绝(握手值:object)->dict|None:
    '错误握手。不是错误对象就返回空'
    if not isinstance(握手值,dict) or set(握手值)!={'type','code','message'}:
        return None
    if 握手值['type']!='error' or not isinstance(握手值['code'],str) or len(握手值['code'])<1 or not isinstance(握手值['message'],str):
        return None
    return 握手值

class 输入端:
    '写入要等到身份核对通过'

    def __init__(自身,通道:共享原生通道):
        '挂到所属通道'
        自身._通道=通道
        自身._监听={}

    def 监听(自身,事件:str,回调:可调用)->可调用:
        '登记错误或关闭'
        自身._监听.setdefault(事件,[]).append(回调)
        def 取消():
            '调用即取消这次登记'
            回调列表=自身._监听.get(事件,[])
            if 回调 in 回调列表:
                回调列表.remove(回调)
        return 取消

    def 发出(自身,事件:str,数据:object=None):
        '回调期间可能取消登记，所以先复制列表'
        for 回调 in list(自身._监听.get(事件,[])):
            if 数据 is None:
                回调()
            else:
                回调(数据)

    def 写入(自身,数据:str|bytes,回调:可调用|None=None):
        '等到套接字就绪再写。失败交给回调'
        try:
            if isinstance(数据,str):
                数据=数据.encode('utf-8')
            自身._通道.写到套接字(数据)
            if 回调 is not None:
                回调(None)
        except Exception as 错误:
            if 回调 is not None:
                回调(错误)
            else:
                raise

    def 销毁(自身,错误:object=None):
        '关闭通道。有错误再发出'
        自身._通道.关闭()
        if 错误 is not None:
            自身.发出('error',错误)

class 共享原生通道:
    '准备或加入原生进程。写入要等到身份核对通过'

    def __init__(自身,所有者:上下文,配置:原生运行配置):
        '启动连接。失败也会让完成结束'
        自身._所有者=所有者
        自身._配置=配置
        自身.标准输出=字节流()
        自身.标准输入=输入端(自身)
        自身._启动原因=None
        自身._就绪=threading.Event()
        自身._就绪错误=None
        自身._套接字=None
        自身._已连接=False
        自身._关闭中=False
        自身._完成=threading.Event()
        自身._完成错误=None
        自身._套接字结束=threading.Event()
        自身._套接字错误=None
        自身._启动器=None
        自身._启动器结束=None
        自身._启动器已结束=False
        自身._清理失败=None
        def 连接超时():
            '超过连接截止就记下超时。套接字和启动进程都继续'
            if 自身._启动原因 is None:
                自身._启动原因=传输错误('原生连接超过了 '+str(配置.连接超时毫秒)+' 毫秒')
        自身._启动定时=线程调度器.排期(配置.连接超时毫秒,连接超时)
        自身._清理定时=None
        threading.Thread(target=自身._跑,daemon=True).start()

    def 关闭(自身):
        '等连接自己就绪或到点，再停止写入'
        if 自身._关闭中:
            return
        if not 自身._已连接:
            自身._就绪.wait()
        if 自身._关闭中:
            return
        自身._关闭中=True
        自身._启动定时()
        if not 自身._已连接:
            return
        else:
            try:#让对端收完
                自身._套接字.shutdown(socket.SHUT_WR)
            except OSError:#可能已经关了
                pass
            def 清理超时():
                '宽限内没清理完，只记下超时'
                自身._清理失败=传输错误('原生连接没有在 '+str(自身._配置.宽限毫秒)+' 毫秒内完成清理')
            自身._清理定时=线程调度器.排期(自身._配置.宽限毫秒,清理超时)

    def 等待关闭(自身):
        '阻塞到连接和它拥有的启动进程都关闭'
        自身._完成.wait()
        if 自身._完成错误 is not None:
            raise 自身._完成错误

    def 写到套接字(自身,数据:bytes):
        '就绪之前阻塞。正在关闭则拒绝'
        自身._就绪.wait()
        if 自身._就绪错误 is not None:
            raise 自身._就绪错误
        if 自身._关闭中:
            raise 传输错误('原生连接正在关闭')
        自身._套接字.sendall(数据)

    def _跑(自身):
        '连接、搬运字节，然后清理'
        失败=None

        #握手通过后停掉连接定时，再堵到对端把套接字关掉
        try:
            套接字=自身._连接(自身._准备())
            自身._启动定时()
            自身._已连接=True
            自身._套接字=套接字
            自身._就绪.set()
            自身._套接字结束.wait()

        #失败时优先沿用关闭或超时原因，并放开还堵在写入上的调用
        except Exception as 错误:
            原因=自身._启动原因 if 自身._启动原因 is not None else 错误
            失败=作为错误(原因)
            自身._就绪错误=失败
            自身._就绪.set()

        #收尾时停掉定时器、关掉套接字，并等启动进程自己结束
        finally:
            自身._启动定时()
            if 自身._清理定时 is not None:
                自身._清理定时()
            自身._关闭中=True
            if 自身._套接字 is not None:
                try:
                    自身._套接字.close()
                except OSError:#可能已经关了
                    pass
            try:
                自身._清理()
            except Exception as 错误:
                if 自身._清理失败 is None:
                    自身._清理失败=作为错误(错误)

            #清理没完成就用清理错误结束；否则才用连接失败
            自身.标准输入.销毁()
            if 自身._清理失败 is not None:
                自身.标准输出.销毁(自身._清理失败)
                自身._完成错误=自身._清理失败
            elif 失败 is not None:
                自身.标准输出.销毁(失败)
                自身._完成错误=失败
            else:
                自身.标准输出.结束()
            自身._完成.set()

    def _准备(自身)->dict:
        '解析真实可执行文件，并确认每用户运行目录'
        辅助路径=os.path.realpath(自身._配置.辅助路径)
        文件=open(辅助路径,'rb')
        try:
            运行时键=hashlib.sha256(文件.read()).hexdigest()#内容地址
        finally:
            文件.close()
        用户=当前用户编号()
        目录='/tmp/dsh-cua-'+str(用户)
        try:
            os.mkdir(目录,0o700)#只有所有者
        except FileExistsError:#继续检查
            pass
        except OSError as 错误:
            if getattr(错误,'errno',None)!=17:#不是 EEXIST
                raise
        状态=os.lstat(目录)#不跟随链接
        if not stat.S_ISDIR(状态.st_mode) or 状态.st_uid!=用户 or (状态.st_mode & 0o777)!=0o700:
            raise 传输错误('原生运行时目录必须是当前用户拥有的、仅所有者可访问的真实目录')
        return {'helperPath':辅助路径,'runtimeKey':运行时键,'directory':目录}

    def _确保共享(自身,位置:dict):
        '短命启动进程保证共享服务在听'
        自身._启动器已结束=False
        自身._启动器=自身._所有者.subprocess.启动(启动规格(
            (位置['helperPath'],'--ensure-shared','--runtime-key',位置['runtimeKey'],'--runtime-directory',位置['directory'],'--startup-timeout-ms',str(自身._配置.连接超时毫秒)),
            自身._配置.工作目录,
            三路输入输出('ignore',收集模式(8192),收集模式(8192)),
            自身._配置.宽限毫秒,
        ))
        自身._启动器.完成.wait()
        结局=自身._启动器.退出事实[0]
        范围=自身._启动器.等待退出()#整棵树
        自身._启动器已结束=True
        if 范围 is False:#树没退出
            raise 传输错误('原生启动器进程范围没有关闭')
        if 结局.退出码!=0 or 结局.信号 is not None:
            标准误=''
            if 自身._启动器.收集 is not None and 自身._启动器.收集.标准错误 is not None:
                标准误=自身._启动器.收集.标准错误.自偏移读取(0).文本 or ''
            后缀=': '+标准误 if 标准误 else ''
            raise 传输错误('原生启动器失败（退出 '+str(结局.退出码)+'，信号 '+str(结局.信号)+'）'+后缀)

    def _连接(自身,位置:dict)->object:
        '共享进程可能在接入前退出，这时隔 25 毫秒再试。墙钟到点或提前关闭直接失败'
        while True:
            if 自身._启动原因 is not None:
                raise 自身._启动原因
            自身._确保共享(位置)
            if 自身._启动原因 is not None:
                raise 自身._启动原因
            套接字=自身._连接一次(os.path.join(位置['directory'],位置['runtimeKey']+'.sock'),位置['runtimeKey'])
            if 套接字 is not None:
                return 套接字
            if 自身._启动原因 is not None:
                raise 自身._启动原因
            time.sleep(0.025)

    def _连接一次(自身,路径:str,运行时键:str)->object|None:
        '连上并核对握手。还没准入就遇到可重试错误时返回空'
        套接字=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        自身._套接字=套接字
        准入='pending'

        #送出问候后只攒到第一行，超过字节上限就记成拒绝
        try:
            套接字.connect(路径)
            线路=自身._配置.转字典()
            你好={'type':'hello','protocol':1,'runtimeKey':运行时键,'config':{
                'maxRequestBytes':线路['maxRequestBytes'],'maxResponseBytes':线路['maxResponseBytes'],
                'axTimeoutMs':线路['axTimeoutMs'],'textEventIntervalMs':线路['textEventIntervalMs'],
                'screenshotTimeoutMs':线路['screenshotTimeoutMs'],'timeoutMs':线路['timeoutMs'],'graceMs':线路['graceMs'],
            }}
            套接字.sendall((json.dumps(你好,separators=(',',':'),ensure_ascii=False)+'\n').encode('utf-8'))
            缓冲=b''
            while b'\n' not in 缓冲:
                可读,_,_=select.select([套接字],[],[],0.05)
                if len(可读)==0:
                    continue
                数据块=套接字.recv(握手字节上限)
                if len(数据块)==0:
                    raise 传输提前结束('原生套接字在握手之前结束')
                if len(缓冲)+len(数据块)>握手字节上限 and b'\n' not in 数据块[:握手字节上限-len(缓冲)]:
                    准入='refused'
                    raise 传输错误('原生握手超过了字节上限')
                缓冲+=数据块
            换行=缓冲.index(10)#10 是换行
            握手行=缓冲[:换行]
            其余=缓冲[换行+1:]
            握手对象=json.loads(握手行.decode('utf-8'))

            #身份相符才收下，并把行尾多出的字节先推进标准输出
            拒绝=解析拒绝(握手对象)
            if 拒绝 is not None:
                准入='refused'
                raise 从传输拒绝(拒绝['code'],拒绝['message'])
            解析就绪(握手对象,运行时键)
            准入='accepted'
            if len(其余)>0:
                自身.标准输出.发出('data',其余)
            def 搬运():
                '握手之后的字节进标准输出，套接字结束不结束输出'
                try:
                    while not 自身._关闭中:
                        可读,_,_=select.select([套接字],[],[],0.05)
                        if len(可读)==0:
                            continue
                        数据块=套接字.recv(65536)
                        if len(数据块)==0:
                            break
                        自身.标准输出.发出('data',数据块)
                except Exception as 错误:
                    自身._套接字错误=作为错误(错误)
                finally:
                    自身._套接字结束.set()#主循环可以清理
            threading.Thread(target=搬运,daemon=True).start()
            return 套接字
        except Exception as 错误:
            错误=作为错误(错误)
            try:
                套接字.close()
            except OSError:#可能已经关了
                pass
            if 准入=='pending' and 可重试(错误):
                return None
            raise

        #已经收下的套接字留给关闭路径，没收下的在这里忘掉
        finally:
            if 准入!='accepted':
                自身._套接字=None

    def _清理(自身):
        '等还没结束的启动进程自己结束'
        if 自身._启动器 is None:
            return
        if not 自身._启动器已结束:
            自身._启动器.完成.wait()
            自身._启动器已结束=True
        范围=自身._启动器.等待退出()#整棵树
        if 范围 is False:#树没退出
            raise 传输错误('原生启动器进程范围没有关闭')

def 创建共享原生通道(所有者:上下文,配置:原生运行配置)->共享原生通道:
    '为这个智能体连接共享辅助进程'
    return 共享原生通道(所有者,配置)
