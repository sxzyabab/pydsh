'远程贡献组装的宿主入口：把选定的 Cordis 事件交给网关转发'
import os,json,threading
from collections import deque
from ...内核.作用域 import 获取载体键
from ...类型化远程调用.协议 import 是否远程json值,协议消息错误
from .远程事件 import 远程转发事件

__all__=[
    '生成远程事件源结束原因','远程事件队列','远程事件队列源插件',
    '远程转发事件',
]

def 生成远程事件源结束原因():
    '源关闭原因。不从 Event 上取'
    return 协议消息错误('api-remotes: 转发的 Remote 事件源已结束')

class 远程事件队列源插件:
    '登记本应用选定的 Cordis 事件源'
    依赖=['typertGateway']#网关拥有物理 Remote 流

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '把白名单上的 Cordis 事件登记成网关的转发源'
        上下文=自身.上下文
        def 登记():
            '把事件源交给网关，返回拆除器'
            def 打开():
                '挂上白名单监听并交出迭代器'
                队列=远程事件队列()
                拆除表=[]

                #emit 入队。其余按作用域瀑布等客户端回结果
                for 条目 in 远程转发事件:
                    事件=条目['event']
                    if 条目['mode']=='emit':
                        资源=条目['resources'] if 'resources' in 条目 else None
                        def 发射(*位置参数,事件名=事件,目标=队列,资源表=资源):
                            '把 emit 参数推进队列。参数必须是无损 JSON'
                            参数=list(位置参数)
                            for 下标,参数值 in enumerate(参数):
                                if not 是否远程json值(参数值):
                                    raise 协议消息错误('转发的宿主事件 "'+事件名+'" 第 '+str(下标)+' 个参数不是无损 JSON 数据')
                            帧={'event':事件名,'args':参数}
                            if 资源表 is not None:#白名单上的 resources 原样交给网关
                                帧['resources']=资源表
                            目标.推入帧(帧)
                        拆除表.append(上下文.监听(事件,发射))
                    else:
                        def 转发作用域瀑布(*位置参数,事件名=事件,目标=队列):
                            '把作用域瀑布交给网关。客户端回结果前阻塞，然后返回结果或抛出'
                            #有派发对象时，它占第一个参数
                            if len(位置参数)>=3:
                                载体,请求,下一步=位置参数[0],位置参数[1],位置参数[2]
                            else:
                                载体,请求,下一步=None,位置参数[0],位置参数[1]

                            #没有智能体，或请求没带上这一个，就不能转发
                            载体智能体=获取载体键(载体)#载体 this 上的智能体
                            if 载体智能体 is None:
                                return 下一步()
                            if isinstance(请求,dict) and 'agent' in 请求:
                                智能体=请求['agent']
                            else:
                                智能体=getattr(请求,'agent',None)
                            if 智能体 is None or 智能体 is not 载体智能体:
                                raise TypeError('转发的作用域事件 '+json.dumps(事件名)+' 必须直接携带其智能体')

                            #客户端和下一环都写这个盒子，只留第一次
                            完成=threading.Event()
                            盒子={'值':None,'错误':None}
                            def 记下首次结果(结果值=None,失败=None):
                                '只接受第一次结果'
                                if 完成.is_set():
                                    return
                                盒子['值']=结果值
                                盒子['错误']=失败
                                完成.set()
                            def 解决结局(结局):
                                '客户端给出结果，或把这一环交给下一个监听'
                                if isinstance(结局,dict) and 结局.get('kind')=='result':
                                    记下首次结果(结局.get('value'))
                                    return
                                try:
                                    记下首次结果(下一步())
                                except BaseException as 错误:#下一环的失败写进盒子，等的人再抛
                                    记下首次结果(失败=错误)
                            def 拒绝(错误):
                                '客户端失败'
                                if isinstance(错误,BaseException):
                                    记下首次结果(失败=错误)
                                else:#不是异常就包成 RuntimeError，等的人能抛
                                    记下首次结果(失败=RuntimeError(str(错误)))
                            派发={
                                'event':事件名,'request':请求,
                                'context':{'value':智能体.ctx,'subject':智能体,'agentId':智能体.id},
                                'resolve':解决结局,'reject':拒绝,
                            }

                            #队列已关就直接走下一环，否则等到回写
                            if not 目标.推入帧(派发):
                                return 下一步()
                            完成.wait()
                            if 盒子['错误'] is not None:
                                raise 盒子['错误']
                            return 盒子['值']
                        拆除表.append(上下文.监听(事件,转发作用域瀑布))
                def 清理():
                    '拆除这一次源挂上的监听'
                    for 拆除 in 拆除表:
                        拆除()
                return 队列.迭代(清理)
            return 上下文.typertGateway.登记远程事件(打开,{'home':os.path.expanduser('~')})#家目录随事件源登记
        上下文.副作用(登记,'api-remotes: 转发的 Cordis 事件源')#源和监听随这条纤程拆除

class 远程事件队列:
    '把同步 Cordis 监听接到可拉取迭代'
    def __init__(自身):
        '构造空队列'
        自身.缓冲=deque()
        自身.等待事件=threading.Event()#有帧或结束时放开
        自身.已结束=False

    def 推入帧(自身,帧):
        '入队一帧。已经结束则拒绝，返回是否收下'
        if 自身.已结束:
            return False
        自身.缓冲.append(帧)
        自身.等待事件.set()
        return True

    def 结束(自身,原因):
        '标记结束并叫醒拉取。传入的原因不参与拒绝。重复调用无事'
        if 自身.已结束:
            return
        自身.已结束=True
        自身.等待事件.set()#已在缓冲里的帧还会被交出去

    def 迭代(自身,清理):
        '拉取直至结束。离开时结束队列并拆除监听'
        try:
            while True:#没有自然结束，由载体来关
                if 自身.已结束:
                    return
                while len(自身.缓冲)>0:
                    yield 自身.缓冲.popleft()
                if 自身.已结束:#交出期间可能已经被关掉
                    return
                自身.等待事件.clear()
                while not 自身.已结束 and len(自身.缓冲)==0:
                    自身.等待事件.wait(0.05)#五十毫秒一轮，入队和结束都能打断
        finally:
            自身.结束(生成远程事件源结束原因())
            清理()

default=远程事件队列源插件
