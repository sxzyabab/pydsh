'向人提问。包外传入的请求是 dict，当前唯一的界面提供方负责把答案收回来'
from ...依赖.cordis import 服务
from .异常 import 用户提问错误,提问参数非法,用户取消提问,委托调用方不可提问

def 核对意图(题目):
    '有呈现意图时，批准标签必须是本题的选项，并且要带上被审阅的正文'
    意图=题目['intent'] if 'intent' in 题目 else None
    if 意图 is None:
        return
    选项列表=题目['options'] if 'options' in 题目 else []
    批准=意图['approve'] if 'approve' in 意图 else None
    if not any(选项['label']==批准 for 选项 in 选项列表):
        raise 提问参数非法(
            f'问题 {题目["id"]} 声明的意图 {意图["kind"]} 的批准标签 {批准!r} 没有对应任何一个选项')
    if 'detail' not in 题目 or 题目['detail'] is None:
        raise 提问参数非法(
            f'问题 {题目["id"]} 声明了意图 {意图["kind"]}，但没有它要复查的细节')

def 核对调用方(服务,智能体):
    '调用方必须仍是注册表里的那个对象，并且是运行时根'
    注册表=服务.ctx.获取服务('agents',False)
    if 注册表 is None or 注册表.获取(智能体.id) is not 智能体:
        raise 用户提问错误(
            '提供了智能体时，人工交互需要的是那个仍在活动的精确调用方')
    if not any(运行时根 is 智能体 for 运行时根 in 注册表.诸根()):
        raise 委托调用方不可提问(
            '调用方智能体归另一个活动智能体所有时，人工交互不可用；'
            '把尚未解决的问题或决定写进子智能体的最终结果')

class 用户提问插件(服务):
    '一个活动界面提供方，加上 ask'
    可选依赖=['agents']#核对调用方要在线注册表；缺了这条问答就拒绝
    def __init__(自身,上下文):
        '以 userQuestions 名安装'
        super().__init__(上下文,'userQuestions')
        自身.提供方=None

    def 登记提供方(自身,提供方):
        '登记唯一提供方，返回拆除器。再登记第二个直接拒绝'
        def 安装提供方():
            if 自身.提供方 is not None:
                raise 用户提问错误('用户提问提供方只能登记一次')
            自身.提供方=提供方
            def 拆除提供方():
                自身.提供方=None
            return 拆除提供方
        return 自身.ctx.副作用(安装提供方,'userInteraction.registerProvider()')

    def ask(自身,请求):
        """向活动提供方提问并等人类回答。
        请求是 dict：questions 必填，agent 与 signal 可缺。
        带了 agent 时，只有精确存活的运行时根能问到人。
        """
        问题列表=请求['questions'] if 'questions' in 请求 else None
        if 问题列表 is None or len(问题列表)==0:
            raise 提问参数非法('ask_user_question 至少需要一个问题')
        智能体=请求['agent'] if 'agent' in 请求 else None
        if 智能体 is not None:
            核对调用方(自身,智能体)
        for 题目 in 问题列表:
            核对意图(题目)
        if 自身.提供方 is None:
            raise 用户提问错误('没有登记任何用户提问提供方')
        return 自身.提供方.ask(请求)

__all__=['用户提问错误','提问参数非法','用户取消提问','委托调用方不可提问','用户提问插件']
default=用户提问插件
