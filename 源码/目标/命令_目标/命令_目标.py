'面向人的 /goal 命令。语法词保持英文，给人看的结果用中文'
import re
from ...交互.命令 import 命令定义标识
from ...模型后端.llm import 创建用户消息
from ..目标 import 目标错误

用法='用法：/goal [<目标>|clear|edit <目标>|pause|resume]'
编辑前缀=re.compile(r'(?iu)^edit(?=\s)')
阶段标签表={
    'active':'进行中',
    'paused':'已暂停',
    'blocked':'已阻塞',
    'complete':'已完成',
}
续跑标签表={'armed':'已武装','disarmed':'已解除'}

def 解析目标命令(原始输入):
    '只认本命令的控制词。其余整段当作要创建的目标陈述'
    输入=原始输入.strip()
    if len(输入)==0:
        return {'kind':'show'}
    控制=输入.lower()
    if 控制=='clear':
        return {'kind':'clear'}
    if 控制=='pause':
        return {'kind':'pause'}
    if 控制=='resume':
        return {'kind':'resume'}
    if 控制=='edit':
        return {'kind':'invalid-edit'}
    if 编辑前缀.match(输入) is not None:
        return {'kind':'edit','objective':输入[4:].strip()}
    return {'kind':'create','objective':输入}

def 阶段标签(阶段):
    '把持久阶段显示成中文。未知阶段直接失败'
    if 阶段 not in 阶段标签表:
        raise TypeError(f'未知的目标阶段：{阶段}')
    return 阶段标签表[阶段]

def 续跑标签(武装):
    '把进程内武装显示成中文。未知值原样给出，避免藏住坏数据'
    if 武装 in 续跑标签表:
        return 续跑标签表[武装]
    return 武装

def 命令提示(目标):
    '按当前阶段列出现在还能用的命令'
    阶段=目标['phase']
    if 阶段=='active':
        if 目标['activation']=='armed':
            return '/goal edit <目标>, /goal pause, /goal clear'
        return '/goal edit <目标>, /goal resume, /goal clear'
    if 阶段=='paused' or 阶段=='blocked':
        return '/goal edit <目标>, /goal resume, /goal clear'
    if 阶段=='complete':
        return '/goal <目标>, /goal clear'
    raise TypeError(f'未知的目标阶段：{阶段}')

def 渲染目标(标题,目标):
    '渲染给人看的结果，不露出比较交换用的内部字段名'
    阶段=目标['phase']
    原因=目标['blockedReason'] if 阶段=='blocked' and 'blockedReason' in 目标 else None
    if 阶段=='blocked' and 原因 is None:
        raise TypeError('阻塞中的目标缺少原因')
    行=[标题,f'状态：{阶段标签(阶段)}']
    if 原因 is not None:
        行.append(f'阻塞：{原因["code"]}：{原因["message"]}')
    行.append(f'目标：{目标["objective"]}')
    行.append(f'轮次：{目标["roundsStarted"]}/{目标["maxGoalRounds"]}')
    行.append(f'续跑：{续跑标签(目标["activation"])}')
    行.append('')
    行.append(f'可用命令：{命令提示(目标)}')
    return {'kind':'success','text':'\n'.join(行)}

def 目标引用(目标):
    '当前视图上的比较交换引用'
    return {'id':目标['id'],'revision':目标['revision']}

def 缺少目标(动作):
    '这个操作需要已有目标'
    return {'kind':'error','text':f'当前没有目标，/goal {动作} 需要已有目标。{用法}'}

def 提交目标附件(调用):
    '把本次命令带上的附件作为用户消息，排在目标的下一轮之前'
    附件=调用['attachments'] if 'attachments' in 调用 else ()
    if 附件 is None or len(附件)==0:
        return
    调用['agent'].后续(创建用户消息({
        'content':[*附件,{'type':'text','text':'目标陈述的参考附件。'}],
        'source':{'kind':'user'},
    }))

def 执行目标命令(上下文,调用):
    '把已解析的命令交给目标服务。域拒绝收成命令错误，不把内部码直接抛给界面'
    原文=调用['rawInput'] if 'rawInput' in 调用 else ''
    命令=解析目标命令(原文)
    附件=调用['attachments'] if 'attachments' in 调用 else ()
    if 附件 is None:
        附件=()
    #附件只能跟在创建或编辑的陈述后面
    if len(附件)>0 and 命令['kind']!='create' and 命令['kind']!='edit':
        return {'kind':'error','text':f'附件只能跟在目标陈述后面：/goal <目标> 或 /goal edit <目标>。{用法}'}
    try:
        当前=上下文.goals.获取(调用['agent'])
        种类=命令['kind']
        #没有子命令就展示当前目标，没有目标则印出用法
        if 种类=='show':
            if 当前 is None:
                return {'kind':'success','text':f'当前没有目标。\n{用法}'}
            return 渲染目标('当前目标',当前)
        #光写 edit、后面没有陈述
        if 种类=='invalid-edit':
            return {'kind':'error','text':f'编辑目标必须给出替换陈述。\n{用法}'}
        #未完成时不能另起一条，完成态才允许用新陈述替换
        if 种类=='create':
            if 当前 is not None and 当前['phase']!='complete':
                return {
                    'kind':'error',
                    'text':f'目标已处于{阶段标签(当前["phase"])}。用 /goal edit <目标> 修改，或先 /goal clear 再替换。',
                }
            创建的目标=上下文.goals.创建(调用['agent'],{'objective':命令['objective']})
            提交目标附件(调用)
            return 渲染目标('已创建目标',创建的目标)
        #完成态的 edit 改走创建，其它阶段只换陈述
        if 种类=='edit':
            if 当前 is None:
                return 缺少目标('edit')
            if 当前['phase']=='complete':
                替换的目标=上下文.goals.创建(调用['agent'],{'objective':命令['objective']})
                提交目标附件(调用)
                return 渲染目标('已创建目标',替换的目标)
            编辑的目标=上下文.goals.编辑(调用['agent'],目标引用(当前),{'objective':命令['objective']})
            提交目标附件(调用)
            return 渲染目标('已更新目标',编辑的目标)
        #暂停和恢复渲染新视图；没有当前目标则报错
        if 种类=='pause':
            if 当前 is None:
                return 缺少目标('pause')
            return 渲染目标('已暂停目标',上下文.goals.暂停(调用['agent'],目标引用(当前)))
        if 种类=='resume':
            if 当前 is None:
                return 缺少目标('resume')
            return 渲染目标('已恢复目标',上下文.goals.恢复(调用['agent'],目标引用(当前)))
        #清除不渲染视图，只确认已经清掉
        if 种类=='clear':
            if 当前 is None:
                return {'kind':'success','text':'没有可清除的目标。'}
            上下文.goals.清除(调用['agent'],目标引用(当前))
            return {'kind':'success','text':'目标已清除。'}
        raise TypeError(f'未知的目标命令：{命令}')
    except 目标错误:
        return {'kind':'error','text':f'这条命令和当前目标状态不符。运行 /goal 查看可用命令。\n{用法}'}

class 命令_目标插件:
    '登记 /goal'
    依赖=['commands','goals']

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 处理(调用):
            return 执行目标命令(上下文,调用)
        上下文.commands.登记({
            'definitionId':命令定义标识('@deepseek-ai/dsh-command-goal'),
            'name':'goal',
            'description':'设置或查看长任务的目标',
            'input':{'hint':'[<objective>|clear|edit <objective>|pause|resume]','attachments':True},
            'handler':处理,
        })

__all__=['命令_目标插件']

default=命令_目标插件
