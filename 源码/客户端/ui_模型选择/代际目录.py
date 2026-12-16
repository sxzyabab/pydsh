'当前 Host 代际的一份模型目录，所有会话选择器共用'
from dataclasses import dataclass as 数据类

__all__=['目录账本状态','代际目录存储','代际目录','构建模型名录']


@数据类
class 目录账本状态:
    '共享模型目录的一份快照'
    目录值:object=None
    状态:str='idle'
    错误:object=None


class 代际目录存储:
    '共享模型目录的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文):
        '从空闲开始'
        自身.上下文=上下文
        自身.状态=目录账本状态()

    def 读快照(自身):
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 设(自身,目录值,状态,错误):
        '换一份目录快照'
        账本=自身.状态
        账本.目录值=目录值
        账本.状态=状态
        账本.错误=错误
        自身.上下文.广播('model-selection/catalog/changed')


def 构建模型名录(上下文,默认选择=None):
    '把内核 LLM 注册表投影成界面读的模型名录。提供方与模型都是 dict'
    if 默认选择 is None:
        默认选择=上下文.agentDefaultModel.当前选择()
    提供方列表=上下文.llm.列出提供方()
    组列表=[]
    失败列表=[]
    for 提供方 in 提供方列表:
        try:
            模型列表=上下文.llm.列出模型(提供方['id'])
            条目表=[]
            for 模型 in 模型列表:
                解析=上下文.llm.解析模型信息(提供方['id'],模型['id'])
                推理=None
                if 解析.推理 is not None:
                    推理块=解析.推理
                    努力列表=[]
                    for 努力项 in 推理块.力度列表:
                        努力={'id':努力项.标识,'name':努力项.名称}
                        if 努力项.描述 is not None:
                            努力['description']=努力项.描述
                        努力列表.append(努力)
                    推理={'efforts':努力列表}
                    if 推理块.默认力度 is not None:
                        推理['defaultEffort']=推理块.默认力度
                条目={'id':模型['id'],'name':模型['name']}
                if 模型.get('description') is not None:
                    条目['description']=模型['description']
                if 推理 is not None:
                    条目['reasoning']=推理
                条目表.append(条目)
            if len(条目表)>0:
                组列表.append({'id':提供方['id'],'name':提供方['name'],'models':条目表})
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
            失败列表.append({'id':提供方['id'],'name':提供方['name'],'message':str(错误)})
    if isinstance(默认选择,dict):
        默认=dict(默认选择)
    else:
        默认={'provider':默认选择.provider,'model':默认选择.model}
        力度=getattr(默认选择,'reasoningEffort',None)
        if 力度 is not None:
            默认['reasoningEffort']=力度
    return {
        'default':默认,
        'routableProviders':[提供方['id'] for 提供方 in 提供方列表],
        'groups':组列表,
        'failures':失败列表,
    }


class 代际目录:
    '当前 Host 代际最多加载一份模型目录'
    def __init__(自身,上下文):
        '记下远程上下文、推理表和空闲快照'
        自身.上下文=上下文
        自身.存储=代际目录存储(上下文)
        自身.推理={}
        自身.世代=0
        自身.飞行=None

    def reasoningFor(自身,选定):
        '读这一代见过的推理元数据。模型已经离开目录也还留着'
        return 自身.推理.get((选定['provider'],选定['model']))

    def load(自身):
        '返回当前代际的目录。已经在飞的那一次不再另打远程'
        态=自身.存储.读快照()
        if 态.状态=='ready' and 态.目录值 is not None:
            return 态.目录值
        if 自身.飞行 is not None:
            return 态.目录值
        世代=自身.世代
        操作=object()
        自身.飞行=操作
        自身.存储.设(态.目录值,'loading',None)
        try:
            目录=构建模型名录(自身.上下文)
            if 世代==自身.世代:
                for 组 in 目录['groups']:
                    for 模型 in 组['models']:
                        自身.推理[(组['id'],模型['id'])]=模型.get('reasoning')
                自身.存储.设(目录,'ready',None)
            return 目录
        except Exception as 错误:
            if 世代==自身.世代:
                自身.存储.设(态.目录值,'error',str(错误))
            raise
        finally:
            if 自身.飞行 is 操作:
                自身.飞行=None
                if 世代!=自身.世代:
                    try:
                        自身.load()
                    except Exception as 错误:
                        自身.上下文.日志.警告('ui-model-selection: 模型目录重载失败',错误)

    def 失效(自身,清空=False):
        '使已加载目录失效。正在加载的那一次结束时会按新世代再载'
        自身.世代+=1
        if 自身.飞行 is not None:
            return
        态=自身.存储.读快照()
        值=None if 清空 else 态.目录值
        自身.存储.设(值,'idle',None)

    def refresh(自身):
        'Host 侧模型输入变了就失效并重载。失败留在目录快照上'
        自身.失效()
        try:
            自身.load()
        except Exception:
            return

    def resetGeneration(自身):
        '清掉上一代 Host 的值，再加载这一代'
        自身.推理.clear()
        自身.失效(True)
        try:
            自身.load()
        except Exception:
            return
