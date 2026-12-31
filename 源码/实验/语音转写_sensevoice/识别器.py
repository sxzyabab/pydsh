from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import errno,hashlib,json,os,re,secrets,sys,threading,time,uuid
from urllib.parse import urljoin,urlparse
lazy import requests#只在转发识别请求与准备运行时时用
from ...工具.线程调度 import 线程调度器
from ...工具.超时 import 超时原因
from ...基础设施.通用工具 import 当前毫秒
from .异常 import 语音输入错误,语音下载错误,语音下载停住
from .运行时准备 import 运行时准备工具
from ..语音转写.类型 import 准备状态,转写结果
from ...子进程.子进程 import 启动规格,三路输入输出,收集模式,进程环境
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..语音转写.类型 import 语音输入

__all__=['sensevoice工作者']

码表=(
    ('dns',re.compile(r'^(ENOTFOUND|EAI_AGAIN)$')),
    ('timeout',re.compile(r'^(ETIMEDOUT|ERR_SOCKET_CONNECTION_TIMEOUT|UND_ERR_(CONNECT|HEADERS|BODY)_TIMEOUT)$')),
    ('certificate',re.compile(r'^(CERT_[A-Z_]+|ERR_TLS_CERT_ALTNAME_INVALID|DEPTH_ZERO_SELF_SIGNED_CERT|SELF_SIGNED_CERT_IN_CHAIN|UNABLE_TO_VERIFY_LEAF_SIGNATURE|UNABLE_TO_GET_ISSUER_CERT_LOCALLY)$')),
    ('storage',re.compile(r'^(ENOSPC|EDQUOT|EACCES|EPERM|EROFS)$')),
    ('network',re.compile(r'^(ECONNREFUSED|ECONNRESET|ENETUNREACH|EHOSTUNREACH|EPIPE|UND_ERR_SOCKET)$')),
)

class sensevoice工作者:
    '一台串行工作者，请求拥有取消，空闲回收'
    def __init__(自身,上下文:上下文,配置:dict):
        '记下部署配置并初始化准备步骤'
        #串行队列和准备状态先归零
        自身.上下文=上下文
        自身.配置=配置
        自身.工作者=None
        自身.串行=threading.Lock()
        自身.待处理=0
        自身.空闲定时器=None
        自身.运行时=None
        自身.最后进度=0
        自身.准备任务=None
        #本地模型齐全就不探测下载源
        if 配置['modelDirectory'] is not None and 配置['vadModelPath'] is not None:
            自身.downloadSources=()
        else:
            源表=配置['modelOrigins'] if 配置['modelOrigin'] is None else [配置['modelOrigin']]
            见过的原点=set()
            原点列表=[]
            for 源 in 源表:
                from urllib.parse import urlparse
                原点=urlparse(源).scheme+'://'+urlparse(源).netloc
                if 原点 not in 见过的原点:
                    见过的原点.add(原点)
                    原点列表.append(原点)
            自身.downloadSources=tuple(原点列表)
        #准备步骤按是否要下模型和 VAD 排
        种类=['check']
        if 配置['modelDirectory'] is None:
            种类.append('model')
        if 配置['vadModelPath'] is None:
            种类.append('vad')
        种类.extend(['verify','load'])
        自身.状态={'phase':'unprepared','steps':[{'kind':步骤种类,'status':'pending'} for 步骤种类 in 种类]}

    def 读快照(自身)->准备状态:
        '当前 Host 拥有的准备态'
        return 准备状态.从原始(自身.状态)

    def 订(自身,监听:可调用)->可调用:
        '把 preparation-changed 转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听('speech-sensevoice/preparation-changed',变化)

    def 发布(自身,状态:dict):
        '合并步骤并节流下载进度'
        if 自身.准备任务 is not None and 状态['phase'] in ('ready','standby','unprepared','failed','cancelled'):
            自身.准备任务['completed']=True
        先前=自身.状态
        步骤=状态.get('steps')
        if 步骤 is None:
            步骤=[]
            for 步骤项 in 先前['steps']:
                #按上游提前返回合并一步
                if 状态['phase']=='ready':
                    步骤.append({**步骤项,'status':'complete'})
                elif 状态.get('step')=='check' and 步骤项['kind']!='check':
                    步骤.append({'kind':步骤项['kind'],'status':'pending'})
                elif 状态.get('step')==步骤项['kind'] and 步骤项['status']=='running':
                    步骤.append(步骤项)
                elif 状态.get('step')==步骤项['kind']:
                    步骤.append({'kind':步骤项['kind'],'status':'running','startedAt':当前毫秒()})
                elif 步骤项['status']!='running':
                    步骤.append(步骤项)
                elif 状态['phase']=='standby':
                    步骤.append({**步骤项,'status':'cancelled'})
                elif 状态['phase'] in ('failed','cancelled'):
                    步骤.append({**步骤项,'status':状态['phase']})
                elif 状态.get('step') is None:
                    步骤.append(步骤项)
                else:
                    步骤.append({**步骤项,'status':'complete'})
        自身.状态={**状态,'steps':步骤}
        现在=time.perf_counter()*1000
        if (
            状态['phase']=='downloading' and 先前.get('phase')=='downloading'
            and 状态.get('resource')==先前.get('resource')
            and 状态.get('completedBytes')!=状态.get('totalBytes')
            and 现在-自身.最后进度<自身.配置['progressIntervalMs']
        ):
            return
        自身.最后进度=现在
        自身.上下文.广播('speech-sensevoice/preparation-changed')

    def inspect(自身):
        '启用时检查磁盘缓存，完整则进入 standby'
        def 执行检查():
            '检查'
            自身.发布({'phase':'checking','step':'check','startedAt':当前毫秒()})
            #只检查缓存，不下载、不写、不启动工作者
            解析=运行时准备工具.解析运行时(自身.配置)
            if 运行时准备工具.校验运行时(自身.配置,解析['paths'],解析['lock']):
                运行时=解析['paths']
            else:
                运行时=None
            自身.运行时=运行时
            步骤=[]
            for 步骤项 in 自身.状态['steps']:
                完成=步骤项['kind']=='check' or (运行时 is not None and 步骤项['kind']!='load')
                步骤.append({'kind':步骤项['kind'],'status':'complete' if 完成 else 'pending'})
            自身.发布({'phase':'standby' if 运行时 else 'unprepared','steps':步骤})
        自身.跑准备(执行检查)

    def prepare(自身,选项:dict|None=None):
        '启动或加入一次固定下载源的准备'
        if 选项 is None:
            选项={}
        所选源=选项.get('downloadSource')
        if 所选源 is not None and 所选源 not in 自身.downloadSources:
            raise RuntimeError('语音下载源不可用')
        配置=自身.配置 if 所选源 is None else {**自身.配置,'modelOrigin':所选源}
        def 执行准备(用配置:dict=配置):
            '启动工作者'
            自身.启动(用配置)
        自身.跑准备(执行准备,所选源)

    def 跑准备(自身,准备回调:可调用,下载源:str|None=None):
        '同时只允许一个准备任务'
        if 自身.准备任务 is not None and 自身.准备任务['downloadSource']!=下载源:
            raise RuntimeError('更换下载源之前请先取消准备')
        if 自身.准备任务 is not None or 自身.工作者 is not None:
            return
        任务={'completed':False,'downloadSource':下载源,'settled':threading.Event()}
        自身.准备任务=任务
        def 执行():
            '入队准备'
            try:
                自身.入队(准备回调)
            except Exception as 错误:
                失败状态={'phase':'failed','message':str(错误)}
                if isinstance(错误,语音下载错误):
                    失败状态['download']=错误.download
                自身.发布(失败状态)
            finally:
                任务['settled'].set()
                自身.准备任务=None
        threading.Thread(target=执行,daemon=True).start()

    def cancel(自身):
        '取消未完成准备；已完成就绪保留。当前线程等到准备任务结清后返回'
        任务=自身.准备任务
        if 任务 is None:
            return None
        任务['settled'].wait()
        return None

    def transcribe(自身,输入:语音输入,信号:object)->转写结果:
        '有界排队'
        def 执行转写()->转写结果:
            '执行'
            return 自身.执行(输入)
        return 自身.入队(执行转写)

    def 入队(自身,运行回调:可调用)->转写结果|None:
        '串行队列'
        if 自身.待处理>=自身.配置['maxPending']:
            raise RuntimeError('语音转写队列已满')
        if 自身.空闲定时器 is not None:
            自身.空闲定时器()
            自身.空闲定时器=None
        自身.待处理+=1
        try:
            with 自身.串行:
                return 运行回调()
        finally:
            自身.待处理-=1
            if 自身.待处理==0 and 自身.配置['idleTimeoutMs']>0:
                def 空闲():
                    '停工作者'
                    with 自身.串行:
                        自身.停止()
                自身.空闲定时器=线程调度器.排期(自身.配置['idleTimeoutMs'],空闲)

    def 启动(自身,准备配置:dict|None=None)->dict:
        '唤醒或新建工作者'
        #已有且未关就复用
        if 准备配置 is None:
            准备配置=自身.配置
        if 自身.工作者 is not None and 自身.工作者['closed']:
            自身.停止()
        if 自身.工作者 is not None:
            return 自身.工作者
        #按是否已缓存发布检查或加载，再拉起工作进程
        已缓存=自身.运行时 is not None
        if not 已缓存:
            自身.发布({'phase':'checking','step':'check','startedAt':当前毫秒()})
        if 自身.运行时:
            运行时=自身.运行时
        else:
            #解析捆绑运行时并按需准备已校验 ONNX
            配置=准备配置
            报告=自身.发布
            解析=运行时准备工具.解析运行时(配置)
            资产锁=解析['lock']
            模型根=解析['modelRoot']
            路径=解析['paths']
            def 下载(资产:dict,模型目录:str,步骤:str):
                '缺失才下'
                if 运行时准备工具.匹配资产(os.path.join(模型目录,资产['name']),资产):
                    return
                源表=配置['modelOrigins'] if 配置['modelOrigin'] is None else [配置['modelOrigin']]
                #先成功的 HEAD 优先，其余保留作下载回退
                资产网址=资产['url']
                源列表=源表
                路径段=urlparse(资产网址).path
                网址表=[]
                见过的网址=set()
                for 源 in 源列表:
                    候选网址=urljoin(源.rstrip('/')+'/',路径段.lstrip('/'))
                    if 候选网址 not in 见过的网址:
                        见过的网址.add(候选网址)
                        网址表.append(候选网址)
                if len(网址表)==1:
                    排好=网址表
                else:
                    首选=[None]#探测结果；探测线程按参数共享这个列表，不能换成 nonlocal
                    探测锁=threading.Lock()
                    线程=[]
                    def 探测(网址:str,结果:list,探测锁:object):
                        '一次 HEAD'
                        try:
                            应答=requests.head(网址,allow_redirects=True,timeout=30)
                            if not 应答.ok:
                                raise RuntimeError('模型源探测返回 HTTP '+str(应答.status_code))
                            with 探测锁:
                                if 结果[0] is None:
                                    结果[0]=网址
                        except Exception:
                            return
                    for 网址 in 网址表:
                        探测线程=threading.Thread(target=探测,args=(网址,首选,探测锁),daemon=True)
                        线程.append(探测线程)
                        探测线程.start()
                    for 探测线程 in 线程:
                        探测线程.join()
                    if 首选[0] is None:
                        排好=网址表
                    else:
                        排好=[首选[0]]+[候选网址 for 候选网址 in 网址表 if 候选网址!=首选[0]]
                网址表=排好
                下标=0
                while 下标<len(网址表):
                    try:
                        def 带步(状态:dict,步骤名:str=步骤):
                            '叠步骤'
                            报告({**状态,'step':步骤名})
                        #下到唯一部分文件，校验后原子发布
                        下载资产={**资产,'url':网址表[下标]}
                        目标目录=模型目录
                        目标=os.path.join(目标目录,下载资产['name'])
                        部分=目标+'.'+uuid.uuid4().hex+'.part'
                        源=requests.compat.urlparse(下载资产['url']).scheme+'://'+requests.compat.urlparse(下载资产['url']).netloc
                        try:
                            os.makedirs(目标目录,exist_ok=True)
                            if 运行时准备工具.匹配资产(目标,下载资产):
                                pass
                            else:
                                #流式写入部分文件，超长或哈希不对就失败
                                try:
                                    应答=requests.get(下载资产['url'],stream=True,timeout=60)
                                    源=应答.url.split('/')[0]+'//'+应答.url.split('/')[2] if '://' in 应答.url else 源
                                    if not 应答.ok:
                                        raise 语音下载错误({'resource':下载资产['name'],'source':源,'reason':'http','status':应答.status_code})
                                    摘要=hashlib.sha256()
                                    完成字节=0
                                    def 发布进度():
                                        '下载进度'
                                        带步({'phase':'downloading','resource':下载资产['name'],'completedBytes':完成字节,'totalBytes':下载资产['bytes']})
                                    发布进度()
                                    with open(部分,'xb') as 文件:
                                        for 数据块 in 应答.iter_content(65536):
                                            if not 数据块:
                                                continue
                                            完成字节+=len(数据块)
                                            if 完成字节>下载资产['bytes']:
                                                raise 语音下载错误({'resource':下载资产['name'],'source':源,'reason':'integrity'})
                                            摘要.update(数据块)
                                            文件.write(数据块)
                                            发布进度()
                                    if 完成字节!=下载资产['bytes'] or 摘要.hexdigest()!=下载资产['sha256']:
                                        raise 语音下载错误({'resource':下载资产['name'],'source':源,'reason':'integrity'})
                                    #校验通过后原子改名；部分文件在 finally 里清掉
                                    os.replace(部分,目标)
                                finally:
                                    if os.path.exists(部分):
                                        os.remove(部分)
                        except Exception as 错误:
                            if isinstance(错误,语音下载错误):
                                raise 错误
                            #检查网络与文件系统原因，不公开其消息
                            失败=错误
                            待办=[失败]
                            访过的错误=set()
                            原因='unknown'
                            分类={'reason':原因}
                            while 待办:
                                一项错误=待办.pop(0)
                                if not isinstance(一项错误,Exception) or 一项错误 in 访过的错误:
                                    continue
                                访过的错误.add(一项错误)
                                if isinstance(一项错误,超时原因) or isinstance(一项错误,TimeoutError):
                                    分类={'reason':'timeout'}
                                    break
                                if isinstance(一项错误,OSError) and isinstance(一项错误.errno,int):
                                    错误码=errno.errorcode.get(一项错误.errno)
                                elif 'code' in 一项错误.__dict__:
                                    错误码=一项错误.code
                                else:
                                    错误码=None
                                if isinstance(错误码,str):
                                    已分类=False
                                    for 失败种类,模式 in 码表:
                                        if 模式.match(错误码):
                                            分类={'reason':失败种类,'code':错误码}
                                            已分类=True
                                            break
                                    if 已分类:
                                        break
                                if isinstance(一项错误,TypeError) and str(一项错误)=='fetch failed':
                                    原因='network'
                                上游原因=getattr(一项错误,'__cause__',None)
                                if 上游原因 is not None:
                                    待办.append(上游原因)
                                if isinstance(一项错误,ExceptionGroup):
                                    待办.extend(一项错误.exceptions)
                            else:
                                分类={'reason':原因}
                            载荷={'resource':下载资产['name'],'source':源,**分类}
                            #storage 与 unknown 是本机问题，换源不会好
                            种类=语音下载停住 if 载荷['reason'] in ('storage','unknown') else 语音下载错误
                            raise 种类(载荷,错误)
                        return
                    except Exception as 错误:
                        最后=下标==len(网址表)-1
                        if not isinstance(错误,语音下载错误) or isinstance(错误,语音下载停住) or 最后:
                            raise 错误
                    下标+=1
            if 配置['modelDirectory'] is None:
                报告({'phase':'checking','step':'model','startedAt':当前毫秒()})
                下载(资产锁['models'][配置['precision']],模型根,'model')
                下载(资产锁['tokens'],模型根,'model')
            if 配置['vadModelPath'] is None:
                报告({'phase':'checking','step':'vad','startedAt':当前毫秒()})
                下载(资产锁['vad'],os.path.join(配置['dataRoot'],'models','silero'),'vad')
            报告({'phase':'checking','step':'verify','startedAt':当前毫秒()})
            if not 运行时准备工具.校验运行时(配置,路径,资产锁):
                raise RuntimeError('语音模型校验失败：模型文件缺失或损坏')
            运行时=路径
        自身.运行时=运行时
        自身.发布({'phase':'waking' if 已缓存 else 'loading','step':'load','startedAt':当前毫秒()})
        os.makedirs(自身.配置['dataRoot'],exist_ok=True)
        令牌=secrets.token_hex(32)
        载荷={**自身.配置,**运行时}
        进程=自身.上下文.subprocess.启动(启动规格(
            (sys.executable,运行时['worker'],json.dumps(载荷)),
            自身.配置['dataRoot'],
            三路输入输出('ignore','pipe',收集模式(自身.配置['maxLogBytes'])),
            自身.配置['graceMs'],
            进程环境.从原始({'DSH_SPEECH_TOKEN':令牌,'ELECTRON_RUN_AS_NODE':'1'}),
        ))
        try:
            #读一条有界就绪帧；退出早于就绪则失败
            句柄=进程
            上限=自身.配置['maxLogBytes']
            标准输出=句柄.标准输出
            if 标准输出 is None:
                raise RuntimeError('语音工作进程的标准输出不可用')
            文本=''
            while True:
                输出块=标准输出.read(1)
                if not 输出块:
                    错误文本=句柄.收集.标准错误.自偏移读取(0).文本 if 句柄.收集 is not None and 句柄.收集.标准错误 else ''
                    raise RuntimeError('语音工作进程在就绪前退出：'+错误文本)
                if isinstance(输出块,bytes):
                    文本+=输出块.decode('utf-8')
                else:
                    文本+=输出块
                if len(文本.encode('utf-8'))>上限:
                    raise RuntimeError('语音工作进程的就绪数据超过了字节上限')
                if '\n' in 文本:
                    就绪行=文本.split('\n',1)[0]
                    就绪对象=json.loads(就绪行)
                    端口值=就绪对象['port']
                    if not isinstance(端口值,int) or 端口值<1 or 端口值>65535:
                        raise RuntimeError('语音工作进程就绪数据无效')
                    端口=端口值
                    break
            工作者={'handle':进程,'url':'http://127.0.0.1:'+str(端口),'token':令牌,'closed':False}
            自身.工作者=工作者
            自身.发布({'phase':'ready'})
            def 退出(结算值:object):
                '进程退出（无论成败）进 standby'
                if not 工作者['closed']:
                    工作者['closed']=True
                    自身.发布({'phase':'standby'})
            def 监视退出():
                '进程退出后进 standby'
                进程.完成.wait()
                退出(None)
            threading.Thread(target=监视退出,daemon=True).start()
            return 工作者
        except Exception as 错误:
            进程.等待退出()
            raise 错误

    def 执行(自身,输入:语音输入)->转写结果:
        '就绪或待唤醒才转写'
        阶段=自身.状态['phase']
        if 阶段 not in ('ready','standby'):
            raise RuntimeError('录音前请先准备本地语音提供方')
        try:
            工作者=自身.启动()
            应答=requests.post(
                工作者['url']+'/transcribe?language='+requests.utils.quote(输入.语言),
                headers={'authorization':'Bearer '+工作者['token'],'content-type':'audio/wav'},
                data=bytes(输入.音频),
                timeout=自身.配置['inferenceTimeoutMs']/1000.0,
            )
            try:
                #有界 HTTP 响应；畸形输出使本次失败
                响应体=应答.content
                if len(响应体)>自身.配置['maxResponseBytes']:
                    raise RuntimeError('语音转写文本超过了字节上限')
                转写对象=json.loads(响应体.decode('utf-8'))
                if not 应答.ok:
                    if 应答.status_code in (400,413) and 转写对象.get('code')=='invalid-input':
                        raise 语音输入错误(转写对象['error'])
                    raise RuntimeError(转写对象.get('error') or '语音工作进程失败')
                结果=转写结果(转写对象['text'],转写对象['audioSeconds'],转写对象['inferenceSeconds'])
            except Exception as 错误:
                raise 错误
            return 结果
        except 语音输入错误:
            raise
        except Exception as 错误:
            自身.停止()
            自身.发布({'phase':'standby'})
            raise 错误

    def 停止(自身):
        '等托管进程自己结束'
        工作者=自身.工作者
        if 工作者 is None:
            return
        工作者['closed']=True
        工作者['handle'].等待退出()
        自身.工作者=None
        自身.发布({'phase':'standby'})

    def dispose(自身):
        '停识别器'
        if 自身.空闲定时器 is not None:
            自身.空闲定时器()
        with 自身.串行:
            自身.停止()
        任务=自身.准备任务
        if 任务 is not None:
            任务['settled'].wait()
        return None
