'轨迹目标的值对象：消息节点、助手节点、工具块与调用树、请求头、快照与贡献，以及目标信封'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from ..异常 import 轨迹错误
lazy from .轨迹记录 import (
    助手指标,轨迹用量,请求记录,结果摘要,内容块列,轨迹时长工具,账本格,
)
lazy from ....工具.值 import 部分参数#PTC 分派的流式参数视图

__all__=[
    '用户消息','转向消息','上下文消息','助手节点','助手流式','工具块','调用树','请求头',
    '压缩状态','轨迹快照','系统提示贡献','请求头贡献','消息贡献','助手贡献','工具贡献',
    '压缩贡献','会话结束贡献','回合结束贡献','轨迹信封','最大深度',
]

最大深度=256#父子边允许的最大深度


@数据类(frozen=True)
class 用户消息:
    '用户自己发的一条消息'
    种类:str
    序号:object
    时刻:object
    内容:tuple=()
    来源:object=None


@数据类(frozen=True)
class 转向消息:
    '被收件箱认领的用户消息，也就是插话'
    种类:str
    序号:object
    时刻:object
    内容:tuple=()
    来源:object=None
    消息标识:object=None


@数据类(frozen=True)
class 上下文消息:
    '开发者消息或非用户来源注入的上下文'
    种类:str
    序号:object
    时刻:object
    内容:tuple=()
    来源:object=None
    生产者:object=None
    形态:str|None=None


@数据类(frozen=True)
class 助手节点:
    '一条定稿助手消息'
    序号:object
    时刻:object
    回合:object
    步号:object
    消息标识:object=None
    块列:tuple=()
    用量:轨迹用量|None=None
    提供方:str|None=None
    模型:str|None=None
    计时:助手指标|None=None
    打断:bool=False
    请求选项:object=None

    def 带请求配置(自身,请求选项:object)->助手节点:
        '带上这次请求的提示配置，供详情侧栏看'
        return 助手节点(
            序号=自身.序号,时刻=自身.时刻,回合=自身.回合,步号=自身.步号,
            消息标识=自身.消息标识,块列=自身.块列,用量=自身.用量,
            提供方=自身.提供方,模型=自身.模型,计时=自身.计时,打断=自身.打断,
            请求选项=请求选项,
        )


@数据类(frozen=True)
class 助手流式:
    '还在增长的一步助手块。时间事实由请求头的计时给出'
    回合:object
    步号:object
    块列:tuple=()
    计时:助手指标|None=None


@数据类(frozen=True)
class 工具块:
    '工具调用树里的一个节点。已结算的带结果，未结算的只有参数'
    调用标识:object=None
    父调用标识:object=None
    名称:str|None=None
    参数原文:str|None=None
    参数:object=None
    回合:object=None
    步号:object=None
    时刻:object=None
    已结算:bool=False
    序号:object=None
    内容:tuple=()
    元:object=None
    出错:bool=False
    错误:object=None
    调用时刻:object=None
    子调用:tuple=()

    def 含调用(自身,调用标识:object)->bool:
        '根或子调用里有没有这个标识'
        if 自身.调用标识==调用标识:
            return True
        for 子 in 自身.子调用:
            if 子.含调用(调用标识):
                return True
        return False

    def 结果摘要(自身)->结果摘要|None:
        '错误码、首段文本或图片计数。未结算时是 None'
        if not 自身.已结算:
            return None
        return 结果摘要.从内容(自身.内容 or (),自身.出错,自身.错误)

    def 详情文本(自身)->str:
        '错误名与码、文本块或整份 JSON'
        return 内容块列.详情文本(自身.内容 or (),自身.出错,自身.错误)

    def 源块列(自身)->tuple:
        '结果内容按源顺序收成源块'
        return 内容块列(自身.内容 or ()).源块列()

    def 结果格(自身,序号:int,种类:str)->账本格:
        '把这次调用结算出的结果收成单独一格，供 附结果 并进调用格'
        摘要=自身.结果摘要()
        预览=None if 摘要 is None else 摘要.预览
        结果文=None if 摘要 is None else 摘要.文本
        开始=轨迹时长工具.有限时间(自身.调用时刻)
        return 账本格(
            序号=序号,种类=种类,输出详情=自身.详情文本(),输出块=自身.源块列(),
            结果=结果文,结果预览=预览,出错=自身.出错,
            时间秒=轨迹时长工具.秒差(自身.时刻,自身.调用时刻),
            开始于=开始,绝对时刻=开始,
        )

    def 显示名(自身)->object:
        '这一节点对外显示的调用名'
        if 自身.名称 is not None:
            return 自身.名称
        return 自身.调用标识

    def 带子调用(自身,子调用:tuple|list)->工具块:
        '换上投影出的子树'
        return 工具块(
            调用标识=自身.调用标识,父调用标识=自身.父调用标识,名称=自身.名称,
            参数原文=自身.参数原文,参数=自身.参数,回合=自身.回合,步号=自身.步号,
            时刻=自身.时刻,已结算=自身.已结算,序号=自身.序号,内容=自身.内容,
            元=自身.元,出错=自身.出错,错误=自身.错误,调用时刻=自身.调用时刻,
            子调用=tuple(子调用),
        )

    def 换结果(自身,序号:object,时刻:object,内容:tuple,元:object,出错:bool,错误:object)->工具块:
        '把运行中的调用换成已结算结果'
        return 工具块(
            调用标识=自身.调用标识,父调用标识=自身.父调用标识,名称=自身.名称,
            参数原文=自身.参数原文,参数=自身.参数,回合=自身.回合,步号=自身.步号,
            时刻=时刻,已结算=True,序号=序号,内容=内容,元=元,出错=出错,错误=错误,
            调用时刻=自身.时刻,子调用=自身.子调用,
        )

    def 打断于(自身,边界:dict)->工具块:
        '把未结束的调用收成一条被中断的工具结果'
        return 工具块(
            调用标识=自身.调用标识,父调用标识=自身.父调用标识,名称=自身.名称,
            参数原文=自身.参数原文,参数=自身.参数,回合=自身.回合,步号=自身.步号,
            时刻=边界.get('time'),已结算=True,序号=(边界.get('seq') or 0)-0.8,
            内容=(),出错=True,错误={'name':'Interrupted','code':'interrupted'},
            调用时刻=自身.时刻,子调用=自身.子调用,
        )


class 调用树:
    '一棵工具调用树的运行态。调用表按调用标识存块，父子表记边，逐条事件就地改'
    def __init__(自身,根调用标识:object=None,调用表:dict|None=None,子表:dict|None=None,父表:dict|None=None):
        '空树或从三张表起'
        自身.根调用标识=根调用标识
        自身.调用表={} if 调用表 is None else 调用表
        自身.子表={} if 子表 is None else 子表
        自身.父表={} if 父表 is None else 父表

    @classmethod
    def 从根(类,根:工具块)->调用树:
        '一条根调用起的新树'
        return 类(根调用标识=根.调用标识,调用表={根.调用标识:根})

    def 运行根(自身)->工具块|None:
        '还没结算的根块；已结算或没有根时是 None'
        if 自身.根调用标识 is None:
            return None
        根=自身.调用表.get(自身.根调用标识)
        if 根 is None or 根.已结算:
            return None
        return 根

    def 换根(自身,根:工具块)->调用树:
        '把根块换成新的一份'
        自身.调用表[根.调用标识]=根
        自身.根调用标识=根.调用标识
        return 自身

    def 更新分派(自身,匹配:dict,回合:object,步号:object)->调用树:
        '开始或结算一条子调用'
        事件=匹配['event']
        if 事件.get('type') not in ('tool/ptc-dispatch-start','tool/ptc-dispatch'):
            return 自身
        数据=事件.get('data') or {}
        父=str(数据.get('parentCallId'))
        子=str(数据.get('subCallId'))
        兄弟=自身.子表.get(父) or ()
        位=兄弟.index(子) if 子 in 兄弟 else -1

        #新边不合法，或开始事件重复，就不动树
        if 位<0 and not 自身.接受边(父,子):
            return 自身
        if 事件.get('type')=='tool/ptc-dispatch-start' and 位>=0:
            return 自身

        #开始写入运行块，结束写成工具结果
        先前=自身.调用表.get(子)
        if 事件.get('type')=='tool/ptc-dispatch-start':
            自身.调用表[子]=工具块(
                调用标识=数据.get('subCallId'),父调用标识=数据.get('parentCallId'),
                名称=数据.get('name'),
                参数原文=json.dumps(数据.get('arguments'),ensure_ascii=False),
                参数=部分参数.从对象(数据.get('arguments')),
                回合=回合,步号=步号,时刻=事件.get('time'),
            )
        else:
            if isinstance(先前,工具块):
                参数=先前.参数
            else:
                参数=部分参数.从对象(数据.get('arguments'))
            自身.调用表[子]=工具块(
                调用标识=数据.get('subCallId'),父调用标识=数据.get('parentCallId'),
                名称=数据.get('name'),参数=参数,
                已结算=True,序号=事件.get('seq'),时刻=事件.get('time'),
                内容=tuple(数据.get('content') or ()),元=数据.get('meta'),
                出错=数据.get('isError') is True,错误=数据.get('error'),
                调用时刻=None if not isinstance(先前,工具块) or 先前.已结算 else 先前.时刻,
            )

        #已有这条边只换块，否则补上父子
        if 位<0:
            自身.子表[父]=tuple(兄弟)+(子,)
            自身.父表[子]=父
        return 自身

    def 接受边(自身,父:object,子:object)->bool:
        '拒绝自环、重复父和过深的子树'
        if 父==子 or 子 in 自身.父表:
            return False
        游标=父
        父深=0
        祖先=set()
        while 游标 is not None:
            if 游标==子 or 游标 in 祖先:
                return False
            祖先.add(游标)
            父深+=1
            游标=自身.父表.get(游标)
        待查=[(子,1)]
        后代=set()
        子深=0
        下标=0
        while 下标<len(待查):
            候选标识,候选深=待查[下标]
            下标+=1
            if 候选标识 in 后代:
                return False
            后代.add(候选标识)
            子深=max(子深,候选深)
            for 嵌套 in 自身.子表.get(候选标识) or ():
                待查.append((嵌套,候选深+1))
        return 父深+子深<=最大深度

    def 投影根(自身,打断:dict|None)->工具块|None:
        '把调用树投影成带子调用的块。未结束且步已关则记成打断'
        根=自身.调用表.get(自身.根调用标识)
        if 根 is None:
            return None
        return 自身.投影(根.调用标识,打断,set(),1)

    def 投影(自身,调用标识:object,打断:dict|None,已访:set,深度:int)->工具块|None:
        '递归投影一棵子树'
        块=自身.调用表.get(调用标识)
        if 块 is None:
            return None

        #环上或超过深度就停住，不再往下挂
        if 调用标识 in 已访 or 深度>最大深度:
            return 块.带子调用(())

        #先收子树；未结束且步已关则记成打断
        下一访=set(已访)
        下一访.add(调用标识)
        子调用=[]
        for 子标识 in 自身.子表.get(调用标识) or ():
            孩子=自身.投影(子标识,打断,下一访,深度+1)
            if 孩子 is not None:
                子调用.append(孩子)
        if 块.已结算 or 打断 is None:
            return 块.带子调用(子调用)
        return 块.打断于(打断).带子调用(子调用)


@数据类(frozen=True)
class 压缩状态:
    '一次压缩从开始到结束的匹配。结束与摘要都可能还没到'
    开始:object=None
    摘要:object=None
    结束:object=None
    检查点:object=None

    def 请求(自身)->请求记录|None:
        '收成一条压缩请求。还没从 compaction/start 开时是 None'
        开始事件=(自身.开始 or {}).get('event') or {}
        if 开始事件.get('type')!='compaction/start':
            return None
        摘要事件=(自身.摘要 or {}).get('event') or {}
        结束事件=(自身.结束 or {}).get('event') or {}
        检查点事件=(自身.检查点 or {}).get('event') or {}
        开始数据=开始事件.get('data') or {}
        结束数据=结束事件.get('data') or {}
        已结束=结束事件.get('type')=='compaction/end'
        if not 已结束:
            状态='running'
        elif 结束数据.get('error') is None:
            状态='complete'
        else:
            状态='error'
        请求=请求记录(
            用途='compaction',起始序号=开始事件.get('seq'),回合=开始数据.get('turn'),
            步号=0,开始于=开始事件.get('time'),
            完成于=结束事件.get('time') if 已结束 else None,状态=状态,
            错误=结束数据.get('error') if 已结束 else None,
        )
        if 摘要事件.get('type')=='compaction/summary':
            数据=摘要事件.get('data') or {}
            请求=请求.叠提示(None,None,压缩状态.选项(数据))
            请求=请求.补摘要(
                结果序号=摘要事件.get('seq'),摘要=数据.get('summary'),
                原始输出=数据.get('rawOutput'),
                提供方=数据.get('provider'),模型=数据.get('model'),
                用量=轨迹用量.从提供方(数据.get('usage')),
            )
        if 检查点事件.get('type')=='user/message':
            请求=请求.补替换序号(检查点事件.get('seq'))
        return 请求

    @staticmethod
    def 选项(数据:dict)->dict:
        '压缩请求用的模型选项'
        选项={'provider':数据.get('provider'),'model':数据.get('model'),'purpose':'compaction'}
        if 数据.get('maxTokens') is not None:
            选项['maxTokens']=数据['maxTokens']
        return 选项


@数据类(frozen=True)
class 请求头:
    '一份请求头：序号、时刻、位置、提示快照与可选变更'
    序号:object
    时刻:object
    位置:object
    提示:object=None
    变更:object=None

    def 换系统提示(自身,文本:object,序号:object,时刻:object,位置:object)->请求头:
        '把系统提示换成新文本，并记一条变更'
        提示=dict(自身.提示 or {})
        提示['system']=文本
        return 请求头(
            序号=序号,时刻=时刻,位置=位置,提示=提示,
            变更={'seq':序号,'time':时刻,'kind':'system','previous':自身.提示},
        )


@数据类(frozen=True)
class 轨迹快照:
    '轨迹目标交给视图的一份快照。事件节点是值对象，提示快照仍是线载荷原文'
    事件节点:tuple=()
    事件位置:dict=None
    请求列:tuple=()
    调用模式:dict=None
    流式:助手流式|None=None
    运行中:tuple=()
    系统提示:tuple=()

    def 位置于(自身,序号:object)->object|None:
        '某个事件序号上的位置'
        if 自身.事件位置 is None:
            return None
        return 自身.事件位置.get(序号)

    def 首节点序号(自身)->object:
        '窗口里第一个事件的序号；没有事件时为 0'
        if len(自身.事件节点)==0:
            return 0
        return 自身.事件节点[0].序号 or 0

    def 尾节点序号(自身)->object|None:
        '窗口里最后一个事件的序号；没有事件时为 None'
        if len(自身.事件节点)==0:
            return None
        return 自身.事件节点[-1].序号

    def 截到(自身,头下标:int)->轨迹快照:
        '从某个下标起的一段事件与沾边的请求'
        if 头下标==0:
            return 自身
        事件节点=自身.事件节点[头下标:]
        首序号=0 if len(事件节点)==0 else 事件节点[0].序号 or 0
        请求列=tuple(
            请求 for 请求 in 自身.请求列
            if (请求.起始序号 or 0)>=首序号
            or (请求.结果序号 is not None and 请求.结果序号>=首序号)
        )
        return 轨迹快照(
            事件节点=事件节点,事件位置=自身.事件位置,请求列=请求列,
            调用模式=自身.调用模式,流式=自身.流式,运行中=自身.运行中,
            系统提示=自身.系统提示,
        )

    def 首个助手位置(自身,调用标识:object)->int:
        '第一条含这次调用的助手或工具结果节点的下标；没有时是 -1'
        for 位,节点 in enumerate(自身.事件节点):
            if isinstance(节点,助手节点):
                for 块 in 节点.块列:
                    if isinstance(块,dict) and 块.get('callId')==调用标识:
                        return 位
            elif isinstance(节点,工具块) and 节点.含调用(调用标识):
                return 位
        return -1


################################ 贡献 ################################
@数据类(frozen=True)
class 系统提示贡献:
    '只在系统提示文本被引入时的贡献。提示快照由对话服务给出'
    提示:object=None


@数据类(frozen=True)
class 请求头贡献:
    '一次请求头事实'
    头:请求头|None=None


@数据类(frozen=True)
class 消息贡献:
    '一条消息节点贡献'
    节点:object=None


@数据类(frozen=True)
class 助手贡献:
    '一条助手贡献：定稿节点、流式块与请求三样都可缺'
    节点:助手节点|None=None
    流式:助手流式|None=None
    请求:请求记录|None=None


@数据类(frozen=True)
class 工具贡献:
    '一次工具调用贡献。根块带着整棵子调用树'
    根:工具块|None=None


@数据类(frozen=True)
class 压缩贡献:
    '一次压缩请求贡献'
    请求:请求记录|None=None


@数据类(frozen=True)
class 会话结束贡献:
    '会话结束种子'
    序号:object=None
    时刻:object=None


@数据类(frozen=True)
class 回合结束贡献:
    '一轮结束，可能带失败'
    回合:object=None
    序号:object=None
    时刻:object=None
    错误:str|None=None
    错误码:str|None=None


class 轨迹信封:
    '把一条贡献包进引擎拥有的 target 信封。数据本身是值对象'
    @staticmethod
    def 构造(上下文:dict,锚点序号:object,数据:object)->dict:
        '信封的键由引擎定，位置缺席时记成尚未定位'
        起点=上下文.get('start')
        位置=None
        if isinstance(起点,dict):
            位置=起点.get('location')
        if 位置 is None:
            位置={'kind':'unresolved'}#尚未定位
        return {
            'key':上下文['key'],
            'kind':上下文['kind'],
            'id':上下文['id'],
            'target':'trajectory',
            'anchorSeq':锚点序号,
            'location':位置,
            'data':数据,
        }
