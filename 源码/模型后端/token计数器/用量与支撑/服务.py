'token 计量的插件装配：回放所有者与三个投影单元'
from dataclasses import dataclass as 数据类,replace as 替换
from ....基础设施.通用工具 import 获取内部数据,设置内部数据,存在内部键
from ....依赖.cordis import 服务
from ...llm import 组装助手流
from ...llm import 结构化克隆
from ....内核.会话 import 归一请求头,请求头是否相等,是否表面事件
from ..异常 import 计量错误
from ..投影.分解投影 import 分解投影定义
from ..投影.用量投影 import 用量投影定义,压力投影定义
from ..计价.计价 import 计价内容,计价工具令牌,计价消息 as 纯计价消息,角色开销
from ..投影.表面折叠 import 折叠表面令牌
from ..计价.路由计价 import 计价表面

__all__=[
    '用量令牌','可选头相等','校验配置键','令牌计量',
]

@数据类(frozen=True)
class 测量基线:
    '一次请求压力的锚。用量只在种类为 usage 时有值，交出测量时再按原键组回'
    种类:str
    令牌:int
    用量:dict=None

@数据类(frozen=True)
class 步坐标:
    '一个打开中的回合与步'
    回合:object
    步骤:object

@数据类(frozen=True)
class 用量锚点:
    '最近一次可复用的信封、表面合计与基线'
    请求头:object
    表面令牌:int
    基线:测量基线

@数据类(frozen=True)
class 回放折叠:
    '一份会话已追上的计量折叠'
    已消费:int
    请求头:object
    表面:list
    表面令牌:int
    步起点:object
    锚点:object

def 用量令牌(用量):
    '推理已含在输出里，这里不再加'
    缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
    缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
    return 用量['inputTokens']+(0 if 缓存读 is None else 缓存读)+(0 if 缓存写 is None else 缓存写)+用量['outputTokens']

def 可选头相等(左头,右头):
    '一边缺头时只有两边都缺才相等，无头估算才能接着比表面'
    if 左头 is None or 右头 is None:
        return 左头 is 右头
    return 请求头是否相等(左头,右头)

def 校验配置键(配置):
    '在默认值能把它们藏起来之前拒绝过时或拼错的键'
    if len(配置)==0:
        return
    未知键=next(iter(配置))
    raise 计量错误(f'令牌计量不接受配置，未知键 "{未知键}"')

class 令牌计量(服务):
    'Cordis 空配置槽。回放状态按会话分开折叠'
    Config={}

    def __init__(自身,ctx,配置=None):
        '状态跟会话对象一起回收'
        if 配置 is None:
            配置={}
        super().__init__(ctx,'tokenMeter')
        校验配置键(配置)

        def 挂投影(投影上下文,*位置参数):
            表=投影上下文.sessionProjections
            表.登记(用量投影定义)
            表.登记(压力投影定义)
            表.登记(分解投影定义)

        ctx.依赖启动(['sessionProjections'],挂投影)#有投影注册表才挂

        def 追上(派发对象,会话,事件):
            '还没测量过的会话不跟着事件建档'
            if 存在内部键(会话,'token计量.回放状态'):
                自身._同步(会话)

        ctx.监听('session/event',追上)

    def 测量(自身,会话,请求头=None):
        '经持久尾测量当前请求压力与表面。提供方用量只在信封对上且不低于启发式锚点时复用'
        状态=自身._同步(会话)
        if 请求头 is None:
            记录头=状态.请求头
        else:
            记录头=归一请求头(请求头)
        定价=自身._路由图像计价(记录头)
        文件文本=自身._文件请求文本()
        表面=计价表面(状态.表面,定价,文件文本)
        锚点=状态.锚点
        if 锚点 is not None and 可选头相等(锚点.请求头,记录头):
            基线=锚点.基线
            表面增量=表面.表面令牌-锚点.表面令牌
        elif 记录头 is None and 表面.表面令牌==0:
            基线=测量基线('none',0)
            表面增量=0
        else:
            基线=测量基线('estimated',计价工具令牌(记录头)+表面.表面令牌)#系统提示在表面里，不在工具令牌里
            表面增量=0
        if 基线.用量 is None:
            基线字典={'kind':基线.种类,'tokens':基线.令牌}
        else:
            基线字典={'kind':基线.种类,'tokens':基线.令牌,'usage':基线.用量}
        #交出测量时才把基线和节点组回原来的键
        节点字典=[]
        for 公开节点 in 表面.节点:
            节点字典.append({
                'seq':公开节点.序号,
                'tokens':公开节点.令牌,
                'heuristicTokens':公开节点.启发式令牌,
            })
        return 结构化克隆({
            'logRevision':状态.已消费,
            'baseline':基线字典,
            'surfaceDeltaTokens':表面增量,
            'totalTokens':max(0,基线.令牌+表面增量),
            'surfaceTokens':表面.表面令牌,
            'nodes':节点字典,
        })

    def _路由图像计价(自身,记录头):
        '解析路由模型的图片定价；llm 服务与路由声明时才有'
        if 记录头 is None or 'config' not in 记录头:
            return None
        配置=记录头['config']
        llm=自身.ctx.获取服务('llm')
        if llm is None:
            return None
        return llm.图片请求定价(配置.get('provider'),配置.get('model'))

    def _文件请求文本(自身):
        '已挂载 LLM 服务时解析请求时文件投影'
        llm=自身.ctx.获取服务('llm')
        if llm is None:
            return None
        return llm.文件请求文本

    def 计价消息(自身,消息):
        '启发式计价一条模型可见消息（计价模块纯函数的实例面）'
        return 纯计价消息(消息)

    def _同步(自身,会话):
        '把一份会话的折叠追上当前持久尾'
        状态=获取内部数据(会话,'token计量.回放状态',None)
        if 状态 is None:
            状态=回放折叠(0,None,[],0,None,None)
            设置内部数据(会话,'token计量.回放状态',状态)
        日志=会话.events
        while 状态.已消费<len(日志):
            事件=日志[状态.已消费]
            状态=自身._折事件(会话,状态,事件)
            状态=替换(状态,已消费=状态.已消费+1)
            设置内部数据(会话,'token计量.回放状态',状态)
        return 状态

    def _折事件(自身,会话,状态,事件):
        """在改写回放状态之前校验并准备每一段会失败的部分。

        畸形事件在每次重试时都保持未读，而不是把同一变更部分应用超过一次
        """
        下一头=状态.请求头
        下一步起点=状态.步起点
        下一锚点=状态.锚点
        种类=事件['type']
        数据=事件['data']
        if 种类=='request/header':
            下一头=归一请求头(数据['header'])
        elif 种类=='step/start':
            if 状态.步起点 is not None:
                打开=状态.步起点
                raise 计量错误(
                    'token meter: 序号 '+str(事件['seq'])+' 的 step/start 到来时，回合 '+str(打开.回合)+'/步 '+str(打开.步骤)+' 尚未结束'
                )
            下一步起点=步坐标(数据['turn'],数据['step'])
        elif 种类=='step/end':
            打开=状态.步起点
            if 打开 is None or 打开.回合!=数据['turn'] or 打开.步骤!=数据['step']:
                raise 计量错误(f'token meter: seq {事件["seq"]} 处的 step/end 没有配对的 step/start 事件')
            下一步起点=None
        表面折叠=折叠表面令牌(状态.表面,事件) if 是否表面事件(事件) else None
        if 种类=='assistant/message':
            打开=状态.步起点
            if 打开 is None or 打开.回合!=数据['turn'] or 打开.步骤!=数据['step']:
                raise 计量错误(f'token meter: seq {事件["seq"]} 处的 assistant/message 没有配对的 step/start 事件')
            事件令牌=表面折叠.令牌
            用量=数据['usage'] if 'usage' in 数据 else None
            #循环在step/start之后准入提示词与用户消息；本调用只计价助手前表面
            助手前表面=状态.表面令牌
            if 用量 is not None and 下一头 is not None:
                提供方助手=自身._估算提供方助手(事件)
                锚点表面=助手前表面+提供方助手
                提供方合计=用量令牌(用量)
                估算锚点=计价工具令牌(下一头)+锚点表面#系统提示在表面里，不在工具令牌里
                if 提供方合计>=估算锚点:
                    基线=测量基线('usage',提供方合计,用量)
                else:
                    基线=测量基线('estimated',估算锚点)
                下一锚点=用量锚点(下一头,锚点表面,基线)
            else:
                锚点表面=助手前表面+事件令牌
                下一锚点=用量锚点(
                    下一头,
                    锚点表面,
                    测量基线('estimated',计价工具令牌(下一头)+锚点表面),
                )
        #还没折叠时先沿用旧表面，折叠成功再换掉
        表面列表=状态.表面
        表面合计=状态.表面令牌
        if 表面折叠 is not None:
            表面列表=表面折叠.节点
            表面合计=状态.表面令牌+表面折叠.增量
        return 替换(状态,请求头=下一头,步起点=下一步起点,表面=表面列表,表面令牌=表面合计,锚点=下一锚点)

    def _估算提供方助手(自身,事件):
        '从消息嵌入流重组提供方输出'
        提供方内容=组装助手流(事件['data']['stream'] if 'stream' in 事件['data'] else []).块列表()
        if len(提供方内容)==0:
            return 0
        return 计价内容(提供方内容)+角色开销
