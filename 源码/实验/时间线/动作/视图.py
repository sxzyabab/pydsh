'侧栏、任务坞和工具卡片共用的查看状态。每个会话一份'
from dataclasses import dataclass as 数据类,field as 字段

__all__=['视图状态','草稿状态','创建视图存储','查看状态变了','投影变了']
查看状态变了='timeline/view-changed'#视图存储一次写入广播一次
投影变了='session/projections-invalidated'#会话投影作废广播


@数据类
class 草稿状态:
    '一份讨论草稿。按目标分开，换页也不丢'
    打开:bool=False
    文本:str=''
    标识:object=None
    忙碌:bool=False
    提示键:object=None


@数据类
class 视图状态:
    '会话里看哪棵树、哪一层报告、讨论草稿。不进会话日志'
    任务树:object=None
    折叠:dict[str,list]=字段(default_factory=dict)
    缩放:object=None
    层级:object=None
    滚动毫秒:int=0
    滚动左:int=0
    锚点:object=None
    历史报告:object=None
    当前页:str='tasks'
    历史开:bool=False
    详情:dict[str,list]=字段(default_factory=dict)
    草稿表:dict[str,草稿状态]=字段(default_factory=dict)
    当前毫秒:int=0


class 视图存储:
    '查看状态的写入口。变化用 context 广播'
    def __init__(自身,上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=视图状态()

    def 读快照(自身):
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 记时(自身,毫秒):
        '分钟钟写到查看状态上，面板按同一份状态取锚'
        自身.状态.当前毫秒=毫秒
        自身.上下文.广播(查看状态变了)

    def 打开(自身,树,任务=None):
        '切到任务页，并在给了任务时打开它的详情'
        值=自身.状态
        值.任务树=树
        值.当前页='tasks'
        if 任务 is None:
            值.详情['tasks']=[]
        else:
            值.详情['tasks']=[{
                'target':{'kind':'task','tree':树,'task':任务},
                'scrollTop':0,
            }]
        自身.上下文.广播(查看状态变了)

    def 忘记树(自身,树):
        '这棵树被移除后，不要再停在它的详情上'
        值=自身.状态
        if 值.任务树==树:
            值.任务树=None
        for 页 in ('tasks','timeline'):
            留下=[]
            for 项 in 值.详情.get(页,[]):
                目标=项['target']
                if 目标['kind']=='task' and 目标['tree']==树:
                    continue
                留下.append(项)
            值.详情[页]=留下
        自身.上下文.广播(查看状态变了)

    def 更新(自身,补丁):
        '整份查看状态的浅替换'
        值=自身.状态
        for 字段名,新值 in 补丁.items():
            setattr(值,字段名,新值)
        自身.上下文.广播(查看状态变了)

    def 折叠(自身,树,标识):
        '点一下组标题，展开或收起'
        值=自身.状态
        已有=list(值.折叠.get(树) or [])
        if 标识 in 已有:
            已有=[项 for 项 in 已有 if 项!=标识]
        else:
            已有.append(标识)
        值.折叠[树]=已有
        自身.上下文.广播(查看状态变了)

    def 草稿(自身,键,补丁):
        '讨论草稿按目标分开，换页也不丢'
        值=自身.状态
        当前=值.草稿表.get(键)
        if 当前 is None:
            当前=草稿状态()
            值.草稿表[键]=当前
        for 字段名,新值 in 补丁.items():
            setattr(当前,字段名,新值)
        自身.上下文.广播(查看状态变了)


def 创建视图存储(上下文):
    '会话里看哪棵树、哪一层报告、讨论草稿。不进会话日志'
    return 视图存储(上下文)

