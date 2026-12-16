'一次只跑一个账号操作；观察方只读无凭据视图'
import threading,uuid
from urllib.parse import urlparse

__all__=['失败细节','账号运行时']

def 失败细节(失败):
    '失败操作留下的命令与退出码'
    if 失败.get('exitCode') is None:
        return [失败['command']]
    return [失败['command'],'exit '+str(失败['exitCode'])]

class 账号运行时:
    '串行执行账号操作，并作为插件页 source'
    def __init__(自身,选项):
        自身.选项=选项
        自身.账号=选项['account']
        自身.可取消=set(选项.get('cancellable') or [])
        自身.授权宿主=set(项.lower() for 项 in (选项.get('authorizationHosts') or []))
        自身.执行器=选项['executor']
        自身.日志=选项.get('logger')
        自身.进行中=None
        自身.结果=None
        自身.监听表=set()
        自身.已拆=False
        自身.锁=threading.Lock()

    def 发布(自身,账号):
        自身.账号=账号
        自身._变了()

    def snapshot(自身):
        视图={'account':自身.账号}
        if 自身.进行中 is not None:
            视图['operation']=自身.进行中['view']()
        if 自身.结果 is not None:
            视图['result']=自身.结果
        return 视图

    def start(自身,种类):
        '没有别的操作在跑时起线程，返回这次的 id'
        if 自身.已拆:
            raise RuntimeError(自身.选项['name']+': plugin disposed')
        if 自身.进行中 is not None:
            raise RuntimeError(自身.选项['name']+'：已有账号操作在进行')
        标识=str(uuid.uuid4())
        操作={
            'id':标识,
            'kind':种类,
            'phase':'checking',
            'authorizationUrl':None,
            'failure':None,
            '取消':threading.Event(),
            '完成':threading.Event(),
        }
        def 视图():
            项={
                'id':操作['id'],
                'kind':操作['kind'],
                'phase':操作['phase'],
                'cancellable':操作['phase'] in 自身.可取消,
            }
            if 操作['authorizationUrl'] is not None:
                项['authorizationUrl']=操作['authorizationUrl']
            return 项
        操作['view']=视图
        自身.进行中=操作
        自身.结果=None
        自身._变了()
        def 跑():
            try:
                自身._执行(操作)
            finally:
                操作['完成'].set()
        threading.Thread(target=跑,daemon=True).start()
        return 标识

    def refresh(自身):
        if 自身.进行中 is None and not 自身.已拆:
            自身.start(自身.选项['check'])

    def cancel(自身,标识):
        操作=自身.进行中
        if 操作 is None or 操作['id']!=标识:
            return
        if 操作['phase'] not in 自身.可取消:
            return
        操作['phase']='cancelling'
        操作['取消'].set()
        自身._变了()
        操作['完成'].wait()

    def observe(自身,监听):
        自身.监听表.add(监听)
        def 停():
            自身.监听表.discard(监听)
        return 停

    def dispose(自身):
        自身.已拆=True
        操作=自身.进行中
        if 操作 is not None:
            操作['取消'].set()
            操作['完成'].wait()
        自身.执行器.拆除()

    def _执行(自身,操作):
        'perform 正常返回记成功；取消或其它失败分开收场'
        控制={
            'stage':lambda 阶段:自身._阶段(操作,阶段),
            'offer':lambda 网址:自身._提供链接(操作,网址),
            'run':lambda 命令,参数,选项=None:自身._跑命令(操作,命令,参数,选项),
            'publish':自身.发布,
        }
        try:
            自身.选项['perform'](操作['kind'],控制)
            自身.结果={'id':操作['id'],'kind':操作['kind'],'outcome':'succeeded'}
        except Exception as 错误:
            if 操作['取消'].is_set():
                自身.结果={'id':操作['id'],'kind':操作['kind'],'outcome':'cancelled'}
            else:
                失败=操作['failure'] or {'command':操作['kind'],'exitCode':None}
                自身.结果={'id':操作['id'],'kind':操作['kind'],'outcome':'failed','failure':失败}
                if 自身.日志 is not None:
                    try:
                        自身.日志.warn(自身.选项['name']+': account operation failed: '+str(错误))
                    except Exception:
                        pass#日志只是诊断出口；操作失败已经写进结果
        自身.进行中=None
        自身._变了()

    def _阶段(自身,操作,阶段):
        if 操作['取消'].is_set():
            raise RuntimeError(自身.选项['name']+': cancelled')
        操作['phase']=阶段
        操作['authorizationUrl']=None
        自身._变了()

    def _提供链接(自身,操作,网址):
        '只收下已登记宿主上、不带账号的 https 链接'
        try:
            解析=urlparse(网址)
        except Exception:
            return False
        if 解析.scheme!='https' or 解析.username or 解析.password:
            return False
        主机=(解析.hostname or '').lower()
        if not any(主机==项 or 主机.endswith('.'+项) for 项 in 自身.授权宿主):
            return False
        操作['authorizationUrl']=网址
        自身._变了()
        return True

    def _跑命令(自身,操作,命令,参数,选项=None):
        if 操作['取消'].is_set():
            raise RuntimeError(自身.选项['name']+': cancelled')
        if 选项 is None:
            选项={}
        行回调=选项.get('onLine')
        try:
            结果=自身.执行器.运行(命令,参数,等待用户=bool(选项.get('awaitsUser')),行回调=行回调)
        except Exception:
            操作['failure']={'command':命令,'exitCode':None}
            raise
        操作['failure']={'command':命令,'exitCode':结果['exitCode']}
        if 操作['取消'].is_set():
            raise RuntimeError(自身.选项['name']+': cancelled')
        return 结果

    def _变了(自身):
        for 监听 in list(自身.监听表):
            try:
                监听()
            except Exception:
                pass#一个监听器失败不能阻断其余监听器收到变更通知
