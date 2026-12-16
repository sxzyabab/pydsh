'一个提供方持有共享辅助进程。每个智能体只拥有自己的管道'
import hashlib,json,os,threading,uuid
from dataclasses import dataclass as 数据类
from ..cua import 原生错误,字节流
__all__=['视窗原生运行时']

关闭帧=b'{"type":"closed"}\n'
握手上限=8192

@数据类(frozen=True)
class 视窗辅助:
    '一次 --serve 进程和它的就绪帧'
    句柄:object
    就绪:dict
    运行时键:str

def 读一帧(流):
    '读到第一行 JSON。超限或对端先关都是协议失败'
    缓冲=b''
    while b'\n' not in 缓冲:
        块=流.read(1)
        if not 块:
            raise 原生错误('辅助进程在原生就绪之前结束')
        缓冲=缓冲+块
        if len(缓冲)>握手上限:
            raise 原生错误('原生就绪数据超过了字节上限')
    换行=缓冲.index(10)
    行=缓冲[:换行]
    其余=缓冲[换行+1:]
    try:
        值=json.loads(行.decode('utf-8'))
    except Exception as 错误:
        raise 原生错误('原生就绪帧无效',错误)
    return 值,其余

def 内容摘要(路径):
    '辅助程序文件的 sha256，握手时要和它一致'
    摘要=hashlib.sha256()
    文件=open(路径,'rb')
    try:
        while True:
            块=文件.read(65536)
            if not 块:
                break
            摘要.update(块)
    finally:
        文件.close()
    return 摘要.hexdigest()

class 输入端:
    '写入要等到管道就绪'

    def __init__(自身,通道):
        '挂到所属通道'
        自身._通道=通道
        自身._监听={}

    def 监听(自身,事件,回调):
        '登记错误'
        自身._监听.setdefault(事件,[]).append(回调)

        def 取消():
            '摘掉'
            列表=自身._监听.get(事件,[])
            if 回调 in 列表:
                列表.remove(回调)
        return 取消

    def 写入(自身,数据,回调=None):
        '就绪之前阻塞。正在关闭则拒绝'
        try:
            自身._通道.写(数据)
            if 回调 is not None:
                回调(None)
        except Exception as 错误:
            if 回调 is not None:
                回调(错误)
            else:
                raise

    def 销毁(自身,错误=None):
        '关闭通道'
        自身._通道.关闭()

class 视窗通道:
    '连上共享辅助进程后，把操作字节转给共享原生客户端'

    def __init__(自身,运行时,配置):
        '开始连接。失败也会让等待关闭结束'
        自身._运行时=运行时
        自身._配置=配置
        自身.标准输出=字节流()
        自身.标准输入=输入端(自身)
        自身._流=None
        自身._关闭中=False
        自身._完成=threading.Event()
        自身._完成错误=None
        自身._就绪=threading.Event()
        自身._就绪错误=None
        threading.Thread(target=自身._跑,daemon=True).start()

    def 关闭(自身):
        '写一行 close，等对端确认'
        if 自身._关闭中:
            return
        自身._关闭中=True
        自身._就绪.wait()
        if 自身._流 is None:
            return
        try:
            自身._流.write(b'{"type":"close"}\n')
            自身._流.flush()
        except OSError:
            pass

    def 等待关闭(自身):
        '阻塞到管道和搬运都结束'
        自身._完成.wait()
        if 自身._完成错误 is not None:
            raise 自身._完成错误

    def 写(自身,数据):
        '就绪之前阻塞'
        自身._就绪.wait()
        if 自身._就绪错误 is not None:
            raise 自身._就绪错误
        if 自身._关闭中:
            raise 原生错误('原生连接正在关闭')
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        自身._流.write(数据)
        自身._流.flush()

    def _跑(自身):
        '握手通过后原样转发字节。closed 帧表示清理完成'
        # 先完成 hello 与 ready；对不上的实例直接当协议失败
        失败=None
        try:
            辅助=自身._运行时.取辅助(自身._配置)
            就绪=辅助.就绪
            流=自身._运行时.接通(就绪,自身._配置)
            自身._流=流
            问候={
                'type':'hello',
                'protocol':1,
                'runtimeKey':就绪['runtimeKey'],
                'config':{
                    'maxRequestBytes':自身._配置['maxRequestBytes'],
                    'maxResponseBytes':自身._配置['maxResponseBytes'],
                    'axTimeoutMs':自身._配置['axTimeoutMs'],
                    'textEventIntervalMs':自身._配置['textEventIntervalMs'],
                    'screenshotTimeoutMs':自身._配置['screenshotTimeoutMs'],
                    'timeoutMs':自身._配置['timeoutMs'],
                    'graceMs':自身._配置['graceMs'],
                    'pollIntervalMs':自身._运行时.轮询间隔毫秒,
                    'launchWaitMs':自身._运行时.启动等待毫秒,
                },
            }
            流.write((json.dumps(问候,separators=(',',':'))+'\n').encode('utf-8'))
            流.flush()
            值,其余=读一帧(流)
            if 值.get('type')!='ready' or 值.get('protocol')!=1 or 值.get('runtimeKey')!=就绪['runtimeKey'] or 值.get('instanceId')!=就绪['instanceId']:
                raise 原生错误('Windows 管道属于另一个辅助进程实例')
            自身._就绪.set()
            # 原样转发；正在关闭且缓冲里出现 closed 帧才停
            if len(其余)>0:
                自身.标准输出.发出('data',其余)
            前缀=b''
            while True:
                块=流.read(65536)
                if not 块:
                    break
                自身.标准输出.发出('data',块)
                前缀=前缀+块
                if 关闭帧 in 前缀 and 自身._关闭中:
                    break
                if len(前缀)>len(关闭帧):
                    前缀=前缀[-len(关闭帧):]
        except Exception as 错误:
            # 失败也要叫醒写等待者，finally 里再结束两端
            失败=错误 if isinstance(错误,原生错误) else 原生错误('原生连接失败',错误)
            自身._就绪错误=失败
            自身._就绪.set()
        finally:
            if 自身._流 is not None:
                try:
                    自身._流.close()
                except OSError:
                    pass
            自身.标准输入.销毁()
            if 失败 is not None:
                自身.标准输出.销毁(失败)
                自身._完成错误=失败
            else:
                自身.标准输出.结束()
            自身._完成.set()

class 视窗原生运行时:
    '提供方寿命内最多一个 --serve 进程'

    def __init__(自身,所有者,轮询间隔毫秒,启动等待毫秒,传输):
        '传输是 pipe 或 stdio。stdio 给 WSL 桥'
        自身._所有者=所有者
        自身.轮询间隔毫秒=轮询间隔毫秒
        自身.启动等待毫秒=启动等待毫秒
        自身._传输=传输
        自身._锁=threading.Lock()
        自身._辅助=None
        自身._已释放=False

    def 取辅助(自身,配置):
        '还没有，或上一个已经退出，就再拉起一个'
        with 自身._锁:
            if 自身._已释放:
                raise 原生错误('Windows 计算机操作已拆除')
            if 自身._辅助 is None or 自身._辅助.句柄.done.is_set():
                自身._辅助=自身._启动(配置)
            return 自身._辅助

    def _启动(自身,配置):
        '算出内容摘要再 --serve。就绪帧必须带回同一个实例号'
        路径=os.path.realpath(配置['helperPath'])
        运行时键=内容摘要(路径)
        实例=uuid.uuid4().hex
        句柄=自身._所有者.subprocess.启动({
            'argv':[路径,'--serve','--instance-id',实例,'--runtime-key',运行时键,'--connect-timeout-ms',str(配置['connectTimeoutMs']),'--grace-ms',str(配置['graceMs'])],
            'cwd':配置['cwd'],
            'graceMs':配置['graceMs'],
            'stdio':{'stdin':'pipe','stdout':'pipe','stderr':{'maxBytes':65536}},
        })
        if 句柄.stdout is None:
            raise 原生错误('辅助进程要求用管道传递控制和就绪流')
        值,其余=读一帧(句柄.stdout)
        if 其余:
            raise 原生错误('Windows 辅助进程的就绪数据属于另一个身份，或输出不符合预期')
        if 值.get('type')!='ready' or 值.get('protocol')!=1 or 值.get('runtimeKey')!=运行时键 or 值.get('launcherId')!=实例 or not isinstance(值.get('endpoint'),str):
            raise 原生错误('Windows 辅助进程的就绪数据属于另一个身份，或输出不符合预期')
        值['instanceId']=值.get('instanceId') or 实例
        return 视窗辅助(句柄,值,运行时键)

    def 接通(自身,就绪,配置):
        '本机走命名管道。WSL 用辅助程序自己的 --bridge'
        if 自身._传输=='pipe':
            return open(就绪['endpoint'],'r+b',buffering=0)
        句柄=自身._所有者.subprocess.启动({
            'argv':[配置['helperPath'],'--bridge','--runtime-key',就绪['runtimeKey'],'--connect-timeout-ms',str(配置['connectTimeoutMs']),'--grace-ms',str(配置['graceMs'])],
            'cwd':配置['cwd'],
            'graceMs':配置['graceMs'],
            'stdio':{'stdin':'pipe','stdout':'pipe','stderr':{'maxBytes':65536}},
        })
        if 句柄.stdin is None or 句柄.stdout is None:
            raise 原生错误('Windows 桥需要标准输入和标准输出')

        class 桥:
            '把子进程的标准输入输出收成一个流'
            def write(自身,数据):
                句柄.stdin.write(数据)
            def flush(自身):
                句柄.stdin.flush()
            def read(自身,数量):
                return 句柄.stdout.read(数量)
            def close(自身):
                try:
                    句柄.stdin.close()
                except OSError:
                    pass
        return 桥()

    def 连接(自身,所有者,配置):
        '一个智能体一条管道。进程归提供方，不随智能体退出'
        if 自身._已释放:
            raise 原生错误('Windows 计算机操作已拆除')
        return 视窗通道(自身,配置)

    def 释放(自身):
        '等辅助进程自己退出'
        with 自身._锁:
            自身._已释放=True
            辅助=自身._辅助
        if 辅助 is None:
            return
        句柄=辅助.句柄
        try:
            if 句柄.stdin is not None:
                句柄.stdin.close()
        except OSError:
            pass
        句柄.done.wait()
        if 句柄.等待退出() is False:
            raise 原生错误('Windows 辅助进程范围没有退出')
