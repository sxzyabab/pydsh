'把窗口里的步骤收成轮次行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from .合计 import 会话合计,统计度量
lazy from .折叠 import 调用上限,工具区间并,统计工具次
lazy from .折叠文本 import 是代码模式
lazy from .用量 import 是数

__all__=['统计提问','统计轮次','汇总轮次','回合上下文','汇总合计']

空图=()


@数据类(frozen=True)
class 统计提问:
    '一轮开始时留下的提问'
    文本: str
    图片: tuple
    来源: object
    发送方: object


@数据类(frozen=True)
class 统计轮次:
    '一轮的步骤收成表上的那一行'
    回合: object
    步骤: tuple
    开始时刻: object
    上下文: object
    首词毫秒: object
    首词未完: int
    模型毫秒: object
    模型未完: int
    解码毫秒: object
    每秒词数: object
    输出: object
    工具毫秒: object
    工具墙钟: object
    工具未完: int
    工具次表: tuple
    缓存命中: object
    缓存读: object
    缓存写: object
    缓存上下文: object
    重试: int
    工具错误: int
    工具输出: int
    末步墙钟: object
    进行中: bool
    中断: bool
    中止: bool
    墙钟: object
    压缩表: tuple
    事件表: tuple
    提示: object
    提示图片: tuple
    提示来源: object
    提示发送方: object
    回答: object

    def 成度量(自身)->统计度量:
        '这一轮交给度量格和时间条'
        return 统计度量(
            自身.进行中,自身.开始时刻,自身.墙钟,自身.首词毫秒,自身.模型毫秒,自身.工具毫秒,自身.工具墙钟,
            自身.首词未完,自身.模型未完,自身.工具未完,
            自身.上下文,自身.输出,自身.缓存命中,自身.缓存读,自身.缓存写,自身.缓存上下文,
            自身.每秒词数,自身.重试,自身.中断,自身.中止,
        )


def 触发档(来源:object)->int:
    '人写的提问高于自动上下文。同档保留先到的那条'
    if 来源=='user':
        return 4
    if 来源=='team-message':
        return 3
    if 来源 in ('agent-message','subagent-settled'):
        return 2
    if 来源 in ('goal','schedule','webhook','tool-jobs','cordis-host-runner'):
        return 1
    return 0


def 最后上下文(步骤列:list)->int|None:
    '这一轮最后一次量到的上下文。没用量的步沿用前值'
    上下文=None
    for 步骤 in 步骤列:
        if 是数(步骤.上下文):
            上下文=步骤.上下文
    return 上下文


def 轮次缓存(步骤列:list)->tuple:
    '报了读和提示词的步骤，按词数加权'
    读=0
    写=0
    上下文=0
    量过=False
    for 步骤 in 步骤列:
        if not 是数(步骤.缓存读) or not 是数(步骤.上下文):
            continue
        读=读+步骤.缓存读
        写=写+(步骤.缓存写 or 0)
        上下文=上下文+步骤.上下文
        量过=True
    比例=min(1,读/上下文) if 量过 and 上下文>0 else None
    return 比例,读 if 量过 else None,写 if 量过 else None,上下文 if 量过 else None


def 点名调用(调用列:list)->tuple:
    '按次数从高到低。次数相同保留调用顺序'
    次数={}
    顺序=[]
    for 调用 in 调用列:
        工具名=调用.名称
        if 工具名 is None:
            continue
        if 工具名 not in 次数:
            顺序.append(工具名)
            次数[工具名]=0
        次数[工具名]=次数[工具名]+1
    列=[统计工具次(工具名,次数[工具名]) for 工具名 in 顺序]
    列.sort(key=lambda 条目:条目.次数,reverse=True)
    return tuple(列)


def 并入内层(步骤:统计步骤,内层:list)->统计步骤:
    '代码模式派发并回这一步。运行器本身让位给真正的工具'
    if len(内层)==0:
        return 步骤
    内层调用=[]
    for 份 in 内层:
        内层调用.extend(份.get('calls') or [])
    调用=[条目 for 条目 in 步骤.调用表 if not 是代码模式(条目.名称)]
    调用.extend(内层调用)
    调用.sort(key=lambda 条目:条目.序号 or 0)
    调用=调用[:调用上限]
    字符=0
    错误=0
    for 调用项 in 调用:
        字符=字符+(调用项.字符 or 0)
    for 调用项 in 内层调用:
        if 调用项.错误 is True:
            错误=错误+1
    return 替换(
        步骤,
        调用表=tuple(调用),
        工具次表=点名调用(调用),
        工具输出=字符,
        工具墙钟=工具区间并(调用),
        工具错误=步骤.工具错误+错误,
    )


def 汇总一轮(回合:object,步骤列:list)->统计轮次:
    '一轮的步骤收成表上的那一行'
    首词和=0
    首词未知=0
    模型和=0
    模型未知=0
    解码和=0
    解码未知=0
    输出和=0
    输出未知=0
    工具和=0
    可配对=0
    工具未完=0
    工具墙=0
    量过墙=False
    工具次={}
    工具序=[]
    #把各步的工具次数，以及能相加的时长和词数加总
    for 步骤 in 步骤列:
        for 条目 in 步骤.工具次表:
            工具名=条目.名称
            if 工具名 not in 工具次:
                工具序.append(工具名)
                工具次[工具名]=0
            工具次[工具名]=工具次[工具名]+(条目.次数 or 0)
        if 是数(步骤.首词毫秒):
            首词和=首词和+步骤.首词毫秒
        else:
            首词未知=首词未知+1
        if 是数(步骤.模型毫秒):
            模型和=模型和+步骤.模型毫秒
        else:
            模型未知=模型未知+1
        if 是数(步骤.解码毫秒):
            解码和=解码和+步骤.解码毫秒
        else:
            解码未知=解码未知+1
        if 是数(步骤.输出):
            输出和=输出和+步骤.输出
        else:
            输出未知=输出未知+1
        if 是数(步骤.工具毫秒):
            工具和=工具和+步骤.工具毫秒
            可配对=可配对+1
        if 是数(步骤.工具墙钟):
            工具墙=工具墙+步骤.工具墙钟
            量过墙=True
        工具未完=工具未完+(步骤.工具未完 or 0)
    全部=len(步骤列)
    首=步骤列[0] if 全部>0 else None
    尾=步骤列[-1] if 全部>0 else None
    #墙钟用首步开始到末步结束；还在跑就没有
    墙=None
    if 首 is not None and 尾 is not None and 尾.进行中 is not True and 是数(首.开始时刻) and 是数(尾.结束时刻):
        墙=max(0,尾.结束时刻-首.开始时刻)
    #回答、重试、工具错误和输出从各步里收集
    回答=None
    重试=0
    工具错=0
    工具输出=0
    末步墙=None
    for 步骤 in 步骤列:
        if 步骤.回答 is not None:
            回答=步骤.回答
        重试=重试+(步骤.重试 or 0)
        工具错=工具错+(步骤.工具错误 or 0)
        if 是数(步骤.工具输出):
            工具输出=工具输出+步骤.工具输出
        if 是数(步骤.墙钟):
            末步墙=步骤.墙钟
    比例,读,写,缓存上下文=轮次缓存(步骤列)
    工具列=[统计工具次(工具名,工具次[工具名]) for 工具名 in 工具序]
    工具列.sort(key=lambda 条目:条目.次数,reverse=True)
    return 统计轮次(
        回合,
        tuple(步骤列),
        首.开始时刻 if 首 is not None and 是数(首.开始时刻) else None,
        最后上下文(步骤列),
        None if 首词未知==全部 else 首词和,
        0 if 首词未知==全部 else 首词未知,
        None if 模型未知==全部 else 模型和,
        模型未知,
        None if 解码未知==全部 else 解码和,
        输出和/(解码和/1000) if 解码和>0 and 输出和>0 else None,
        None if 输出未知==全部 else 输出和,
        None if 可配对==0 else 工具和,
        工具墙 if 量过墙 else None,
        0 if 可配对==0 else 工具未完,
        tuple(工具列),
        比例,读,写,缓存上下文,
        重试,工具错,工具输出,末步墙,
        尾 is not None and 尾.进行中 is True,
        any(步骤.中断 is True for 步骤 in 步骤列),
        any(步骤.中止 is True for 步骤 in 步骤列),
        墙,
        (),(),
        None,空图,None,None,
        回答,
    )


def 是空步(步骤:统计步骤)->bool:
    '什么都没量到。中断时追加的空尾巴就是这样'
    return 步骤.上下文 is None and 步骤.首词毫秒 is None and 步骤.模型毫秒 is None and 步骤.工具毫秒 is None and (步骤.工具未完 or 0)==0 and len(步骤.工具次表)==0 and (步骤.墙钟 is None or 步骤.墙钟==0)


def 汇总轮次(节点列:object)->list:
    '已发布节点按轮次归并。代码模式按根调用并回那一步'
    分组={}
    结束于={}
    结束种类={}
    提问={}
    内层={}
    压缩={}
    事件={}
    #按种类把节点分进轮次、提问、结束、内层、压缩和事件
    for 节点 in 节点列:
        数据=节点.get('data') or {}
        种类=数据.get('kind')
        if 种类=='prompt':
            先前=提问.get(数据.get('turn'))
            档=触发档(数据.get('source'))
            正文=数据.get('prompt') or ''
            if 先前 is None or 档>触发档(先前.来源) or (档==触发档(先前.来源) and 先前.文本=='' and 正文!=''):
                提问[数据.get('turn')]=统计提问(
                    正文,
                    tuple(数据.get('images') or 空图),
                    数据.get('source'),
                    数据.get('sender'),
                )
            continue
        if 种类=='end':
            if 是数(数据.get('endTime')):
                结束于[数据.get('turn')]=数据['endTime']
            if 数据.get('closeKind') is not None:
                结束种类[数据.get('turn')]=数据['closeKind']
            continue
        if 种类=='event':
            指标=数据.get('metrics')
            if 指标 is None or not 是数(指标.回合):
                continue
            事件.setdefault(指标.回合,[]).append(指标)
            continue
        if 种类=='compaction':
            指标=数据.get('metrics')
            if 指标 is None or not 是数(指标.回合):
                continue
            压缩.setdefault(指标.回合,[]).append(指标)
            continue
        if 种类=='inner':
            内层键=str(数据.get('turn'))+':'+str(数据.get('step'))
            内层.setdefault(内层键,[]).append(数据)
            continue
        指标=数据.get('metrics')
        if 指标 is None or not 是数(指标.回合):
            continue
        分组.setdefault(指标.回合,[]).append(指标)
    轮次=[]
    顺序=sorted(分组.keys())
    序=0
    #没有边界的桶丢掉；收尾未完成的步，再并上内层调用和提问
    for 回合 in 顺序:
        桶=分组.get(回合)
        if 桶 is None:
            序=序+1
            continue
        步骤列表=sorted(桶,key=lambda 条目:条目.步骤 or 0)
        有界=回合 in 提问 or 回合 in 结束于 or any(步骤.开始时刻 is not None or 步骤.标记=='end' for 步骤 in 步骤列表)
        if not 有界:
            序=序+1
            continue
        下标=0
        while 下标<len(步骤列表)-1:
            当前步=步骤列表[下标]
            if 当前步.进行中 is True:
                步骤列表[下标]=替换(当前步,进行中=False)
            下标=下标+1
        结束时刻=结束于.get(回合)
        if 结束时刻 is not None and len(步骤列表)>1 and 是空步(步骤列表[-1]):
            步骤列表.pop()
        if len(步骤列表)>0:
            最后=步骤列表[-1]
            if 结束时刻 is not None and 最后.结束时刻 is None:
                步骤列表[-1]=替换(
                    最后,
                    结束时刻=结束时刻,
                    墙钟=max(0,结束时刻-最后.开始时刻) if 是数(最后.开始时刻) else None,
                    进行中=False,
                    中止=True,
                )
        合并=[并入内层(步骤,内层.get(str(回合)+':'+str(步骤.步骤)) or []) for 步骤 in 步骤列表]
        合计=汇总一轮(回合,合并)
        提问记录=提问.get(回合)
        合计=替换(
            合计,
            压缩表=tuple(sorted(压缩.get(回合) or [],key=lambda 条目:条目.开始时刻 or 0)),
            事件表=tuple(sorted(事件.get(回合) or [],key=lambda 条目:条目.时刻 or 0)),
        )
        if 序<len(顺序)-1 or 结束时刻 is not None:
            合计=替换(合计,进行中=False)
        if 结束种类.get(回合)=='interrupted':
            合计=替换(合计,中断=True)
        合计=替换(
            合计,
            提示=None if 提问记录 is None or 提问记录.文本=='' else 提问记录.文本,
            提示图片=空图 if 提问记录 is None else 提问记录.图片,
            提示来源=None if 提问记录 is None else 提问记录.来源,
            提示发送方=None if 提问记录 is None else 提问记录.发送方,
        )
        轮次.append(合计)
        序=序+1
    return 轮次


def 回合上下文(回合:统计轮次,口径:str)->int|None:
    '最新取最后一步，累计把各步提示词加起来'
    if 口径=='latest':
        return 回合.上下文
    和=0
    量过=False
    for 步骤 in 回合.步骤:
        if not 是数(步骤.上下文):
            continue
        和=和+步骤.上下文
        量过=True
    return 和 if 量过 else None


def 汇总合计(轮次列:list)->会话合计:
    '已加载窗口的合计。上下文档始终是各步累计'
    步数=0
    输出和=0
    输出量过=False
    读=0
    写=0
    上下文和=0
    缓存量过=False
    首词和=0
    首词量过=False
    首词未完=0
    模型和=0
    模型量过=False
    模型未完=0
    解码和=0
    工具和=0
    工具量过=False
    工具未完=0
    工具墙=0
    墙量过=False
    总和=0
    总量过=False
    #各轮能加的量分别累加，没量到的不进合计
    for 回合 in 轮次列:
        步数=步数+len(回合.步骤)
        if 是数(回合.输出):
            输出和=输出和+回合.输出
            输出量过=True
        if 是数(回合.缓存读) and 是数(回合.缓存上下文):
            读=读+回合.缓存读
            写=写+(回合.缓存写 or 0)
            上下文和=上下文和+回合.缓存上下文
            缓存量过=True
        if 是数(回合.首词毫秒):
            首词和=首词和+回合.首词毫秒
            首词量过=True
        首词未完=首词未完+(回合.首词未完 or 0)
        if 是数(回合.模型毫秒):
            模型和=模型和+回合.模型毫秒
            模型量过=True
        模型未完=模型未完+(回合.模型未完 or 0)
        if 是数(回合.解码毫秒):
            解码和=解码和+回合.解码毫秒
        if 是数(回合.工具毫秒):
            工具和=工具和+回合.工具毫秒
            工具量过=True
        工具未完=工具未完+(回合.工具未完 or 0)
        if 是数(回合.工具墙钟):
            工具墙=工具墙+回合.工具墙钟
            墙量过=True
        if 是数(回合.墙钟):
            总和=总和+回合.墙钟
            总量过=True
    #上下文档按步累计，不看轮次上的口径
    累计=0
    累计量过=False
    for 回合 in 轮次列:
        for 步骤 in 回合.步骤:
            if not 是数(步骤.上下文):
                continue
            累计=累计+步骤.上下文
            累计量过=True
    return 会话合计(
        len(轮次列),步数,
        累计 if 累计量过 else None,
        输出和 if 输出量过 else None,
        min(1,读/上下文和) if 缓存量过 and 上下文和>0 else None,
        读 if 缓存量过 else None,
        写 if 缓存量过 else None,
        上下文和 if 缓存量过 else None,
        首词和 if 首词量过 else None,
        首词未完 if 首词量过 else 0,
        模型和 if 模型量过 else None,
        模型未完,
        输出和/(解码和/1000) if 输出量过 and 解码和>0 and 输出和>0 else None,
        工具和 if 工具量过 else None,
        工具未完,
        工具墙 if 墙量过 else None,
        总和 if 总量过 else None,
    )
