'模型目录快照的只读规格与读取函数。外部 dict 只在这里读一次'
from dataclasses import dataclass as 数据类
from .提供方顺序 import 排列模型提供方

__all__=[
    '力度规格','推理规格','模型规格','失败规格','提供方规格','选择规格','目录规格',
    '候选规格','力度选项规格','派生规格','模型选择份额',
    '读选择规格','读目录规格','读模型选择份额',
]


@数据类(frozen=True)
class 力度规格:
    '一档推理等级的标识与显示名'
    标识:str
    名称:str


@数据类(frozen=True)
class 推理规格:
    '一个模型的推理元数据。默认力度缺席时由提供方决定'
    默认力度:str|None
    等级列:tuple


@数据类(frozen=True)
class 模型规格:
    '目录里的一个模型。推理缺席表示它没有推理等级'
    标识:str
    名称:str
    推理:推理规格|None


@数据类(frozen=True)
class 失败规格:
    '一个提供方的目录加载失败'
    标识:str
    名称:str
    消息:str

    def 显示名(自身):
        '账号提供方的目录名换成人类读法'
        if 自身.标识=='deepseek-account':
            return 'DeepSeek 账号'
        return 自身.名称


@数据类(frozen=True)
class 提供方规格:
    '一个按提供方分组的模型列。模型列已按这一轮查询过滤'
    标识:str
    名称:str
    模型列:tuple

    def 显示名(自身):
        '账号提供方的目录名换成人类读法'
        if 自身.标识=='deepseek-account':
            return 'DeepSeek 账号'
        return 自身.名称


@数据类(frozen=True)
class 选择规格:
    '一条模型选择。力度缺席表示交给提供方默认'
    提供方:str
    模型:str
    力度:str|None

    def 同路由(自身,提供方,模型):
        '提供方与模型都相同就是同一条路由'
        return 自身.提供方==提供方 and 自身.模型==模型

    def 成字典(自身):
        '交给目录服务的选定载荷。力度缺席时不带这个键'
        载荷={'provider':自身.提供方,'model':自身.模型}
        if 自身.力度 != None:
            载荷['reasoningEffort']=自身.力度
        return 载荷


@数据类(frozen=True)
class 目录规格:
    '一份目录快照的只读形状'
    当前:选择规格|None
    待定:选择规格|None
    分组:tuple
    失败:tuple
    状态:str
    错误:str|None
    保留力度:str|None


@数据类(frozen=True)
class 候选规格:
    '目录里的一个可选模型，带所属分组与默认选择'
    所属分组:提供方规格
    模型:模型规格
    默认选择:选择规格


@数据类(frozen=True)
class 力度选项规格:
    '推理面板里的一行'
    选项键:str
    力度:str|None
    标签:str


@数据类(frozen=True)
class 派生规格:
    '一轮渲染要读的全部推导结果'
    候选列:tuple
    过滤:tuple
    可见:tuple
    活跃:int
    当前选择:候选规格|None
    推理:推理规格|None
    有效力度:str|None
    力度文:str|None
    力度选项:tuple
    是否忙碌:bool
    模型文:str
    触发文:str
    触发读法:str
    显示搜索:bool


@数据类(frozen=True)
class 模型选择份额:
    '撰写器模型座位这一轮的外部输入'
    可用:bool
    锁定:bool
    目录:object
    加载目录:object
    选定模型:object


################################ 读取 ################################

def 读选择规格(值):
    '''选择快照归一成只读规格。外部 dict 只在这里读一次。
    值为 None 时返回 None。
    值不是 dict 时抛 TypeError。
    provider、model 必须有。
    reasoningEffort 缺席或为 None 时没有力度。
    '''
    if 值 is None:
        return None
    if type(值) is not dict:
        raise TypeError('模型选择必须是 dict')
    力度=值.get('reasoningEffort')
    return 选择规格(
        提供方=str(值['provider']),
        模型=str(值['model']),
        力度=None if 力度 is None else str(力度),
    )


def 读目录规格(快照):
    '''目录快照归一成只读规格。内部快照只在这里读一次。
    groups 缺席或为 None 时为空；每个分组必须带 id、name、models。
    models 缺席或为 None 时为空；每个模型必须带 id、name。
    reasoning 缺席或为 None 时没有推理；
    efforts 缺席或为 None 时为空；
    defaultEffort 缺席或为 None 时没有默认力度。
    failures 缺席或为 None 时为空；每项必须带 id、name、message。
    current、pending 缺席或为 None 时没有。
    status 必须带；error 缺席或为 None 时没有错误。
    retainedEffort 缺席或为 None 时没有保留力度。
    提供方顺序由 排列模型提供方 决定。
    '''
    #先按提供方顺序走分组和模型，推理等级嵌在模型里
    原始分组=排列模型提供方(list(快照.分组))
    分组=[]
    for 组 in 原始分组:
        if type(组) is not dict:
            raise TypeError('模型目录的每个分组必须是 dict')
        原始模型列=组.get('models')
        if 原始模型列 is None:
            原始模型列=()
        模型列=[]
        for 模型 in 原始模型列:
            if type(模型) is not dict:
                raise TypeError('模型目录的每个模型必须是 dict')
            推理块=模型.get('reasoning')
            推理=None
            if 推理块 is not None:
                if type(推理块) is not dict:
                    raise TypeError('模型的 reasoning 必须是 dict')
                原始等级列=推理块.get('efforts')
                if 原始等级列 is None:
                    原始等级列=()
                等级列=[]
                for 级 in 原始等级列:
                    if type(级) is not dict:
                        raise TypeError('推理等级必须是 dict')
                    等级列.append(力度规格(
                        标识=str(级['id']),
                        名称=str(级['name']),
                    ))
                默认力度=推理块.get('defaultEffort')
                推理=推理规格(
                    默认力度=None if 默认力度 is None else str(默认力度),
                    等级列=tuple(等级列),
                )
            模型列.append(模型规格(
                标识=str(模型['id']),
                名称=str(模型['name']),
                推理=推理,
            ))
        分组.append(提供方规格(
            标识=str(组['id']),
            名称=str(组['name']),
            模型列=tuple(模型列),
        ))
    原始失败列=快照.失败
    if 原始失败列 is None:
        原始失败列=()
    失败列=[]
    for 失败 in 原始失败列:
        if type(失败) is not dict:
            raise TypeError('目录失败项必须是 dict')
        失败列.append(失败规格(
            标识=str(失败['id']),
            名称=str(失败['name']),
            消息=str(失败['message']),
        ))
    错误=快照.错误
    保留力度=快照.保留力度
    return 目录规格(
        当前=读选择规格(快照.当前),
        待定=读选择规格(快照.待定),
        分组=tuple(分组),
        失败=tuple(失败列),
        状态=str(快照.状态),
        错误=None if 错误 is None else str(错误),
        保留力度=None if 保留力度 is None else str(保留力度),
    )


def 读模型选择份额(属性):
    '''撰写器模型座位的份额。外部 dict 只在这里读一次。
    属性不是 dict 时抛 TypeError。
    available 只有 True 才算可用，缺席或其余值都不可用。
    locked 只有 True 才算锁定，缺席或其余值都不锁定。
    目录、load、select 必须有；缺席或为 None 时抛 ValueError。
    页面能力由渲染器补上，这里不读。
    '''
    if type(属性) is not dict:
        raise TypeError('模型选择份额必须是 dict')
    for 键 in ('目录','load','select'):
        if 属性.get(键) is None:
            raise ValueError('模型选择份额缺少 '+键)
    return 模型选择份额(
        可用=属性.get('available') is True,
        锁定=属性.get('locked') is True,
        目录=属性['目录'],
        加载目录=属性['load'],
        选定模型=属性['select'],
    )
