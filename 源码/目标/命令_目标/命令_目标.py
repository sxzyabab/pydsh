'面向人的 /goal 命令。语法词保持英文，给人看的结果用中文'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from ...交互.命令 import 命令定义标识工具,命令成功结果,命令失败结果,命令输入
lazy from ...模型后端.llm import 消息工具
lazy from ..目标 import (
    目标错误,目标引用,活跃阶段,暂停阶段,阻塞阶段,完成阶段,已武装,已解除,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...交互.命令 import 命令调用
    from ..目标 import 目标视图

用法='用法：/goal [<目标>|clear|edit <目标>|pause|resume]'
编辑前缀=re.compile(r'(?iu)^edit(?=\s)')

class 目标命令:
    '一次已解析的 /goal 命令'
    def __init__(自身,种类:str,陈述:str|None=None):
        '种类是 show、clear、pause、resume、edit、invalid-edit、create'
        自身.种类=种类
        自身.陈述=陈述

class 目标命令工具:
    '把目标视图收成给人看的命令结果，并处理比较交换引用与附件'

    @staticmethod
    def 阶段标签(阶段:object)->str:
        '把持久阶段显示成中文。未知阶段直接失败'
        if isinstance(阶段,活跃阶段):
            return '进行中'
        if isinstance(阶段,暂停阶段):
            return '已暂停'
        if isinstance(阶段,阻塞阶段):
            return '已阻塞'
        if isinstance(阶段,完成阶段):
            return '已完成'
        raise TypeError(f'未知的目标阶段：{阶段}')

    @staticmethod
    def 渲染目标(标题:str,目标:目标视图)->命令成功结果:
        '渲染给人看的结果，不露出比较交换用的内部字段名'
        阶段=目标.阶段
        原因=目标.阻塞原因 if isinstance(阶段,阻塞阶段) else None
        if isinstance(阶段,阻塞阶段) and 原因 is None:
            raise TypeError('阻塞中的目标缺少原因')
        行=[标题,f'状态：{目标命令工具.阶段标签(阶段)}']
        if 原因 is not None:
            行.append(f'阻塞：{原因.码}：{原因.说明}')
        行.append(f'目标：{目标.陈述}')
        行.append(f'轮次：{目标.已接纳轮次}/{目标.轮次上限}')
        if isinstance(目标.武装,已武装):
            续跑='已武装'
        elif isinstance(目标.武装,已解除):
            续跑='已解除'
        else:
            续跑=目标.武装
        行.append(f'续跑：{续跑}')
        行.append('')
        if isinstance(阶段,活跃阶段):
            if isinstance(目标.武装,已武装):
                提示='/goal edit <目标>, /goal pause, /goal clear'
            else:
                提示='/goal edit <目标>, /goal resume, /goal clear'
        elif isinstance(阶段,暂停阶段) or isinstance(阶段,阻塞阶段):
            提示='/goal edit <目标>, /goal resume, /goal clear'
        elif isinstance(阶段,完成阶段):
            提示='/goal <目标>, /goal clear'
        else:
            raise TypeError(f'未知的目标阶段：{阶段}')
        行.append(f'可用命令：{提示}')
        return 命令成功结果('\n'.join(行))

    @staticmethod
    def 视图引用(目标:目标视图)->目标引用:
        '当前视图上的比较交换引用'
        return 目标引用(目标.标识,目标.修订)

    @staticmethod
    def 缺少目标(动作:str)->命令失败结果:
        '这个操作需要已有目标'
        return 命令失败结果(f'当前没有目标，/goal {动作} 需要已有目标。{用法}')

    @staticmethod
    def 提交目标附件(调用:命令调用):
        '把本次命令带上的附件作为用户消息，排在目标的下一轮之前'
        附件=调用.附件
        if 附件 is None or len(附件)==0:
            return
        调用.智能体.后续(消息工具.创建用户消息({
            'content':[*附件,{'type':'text','text':'目标陈述的参考附件。'}],
            'source':{'kind':'user'},
        }))

class 命令_目标插件:
    '登记 /goal'
    依赖=['commands','goals']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 处理(调用:命令调用)->命令成功结果|命令失败结果:
            '把已解析的命令交给目标服务。域拒绝收成命令错误，不把内部码直接抛给界面'
            原文=调用.原文
            输入=原文.strip()
            if len(输入)==0:
                命令=目标命令('show')
            else:
                控制=输入.lower()
                if 控制=='clear':
                    命令=目标命令('clear')
                elif 控制=='pause':
                    命令=目标命令('pause')
                elif 控制=='resume':
                    命令=目标命令('resume')
                elif 控制=='edit':
                    命令=目标命令('invalid-edit')
                elif 编辑前缀.match(输入) is not None:
                    命令=目标命令('edit',输入[4:].strip())
                else:
                    命令=目标命令('create',输入)
            附件=调用.附件
            if 附件 is None:
                附件=()
            #附件只能跟在创建或编辑的陈述后面
            if len(附件)>0 and 命令.种类!='create' and 命令.种类!='edit':
                return 命令失败结果(f'附件只能跟在目标陈述后面：/goal <目标> 或 /goal edit <目标>。{用法}')
            try:
                当前=上下文.goals.获取(调用.智能体)
                种类=命令.种类
                #没有子命令就展示当前目标，没有目标则印出用法
                if 种类=='show':
                    if 当前 is None:
                        return 命令成功结果(f'当前没有目标。\n{用法}')
                    return 目标命令工具.渲染目标('当前目标',当前)
                #光写 edit、后面没有陈述
                if 种类=='invalid-edit':
                    return 命令失败结果(f'编辑目标必须给出替换陈述。\n{用法}')
                #未完成时不能另起一条，完成态才允许用新陈述替换
                if 种类=='create':
                    if 当前 is not None and not isinstance(当前.阶段,完成阶段):
                        return 命令失败结果(
                            f'目标已处于{目标命令工具.阶段标签(当前.阶段)}。用 /goal edit <目标> 修改，或先 /goal clear 再替换。')
                    创建的目标=上下文.goals.创建(调用.智能体,命令.陈述)
                    目标命令工具.提交目标附件(调用)
                    return 目标命令工具.渲染目标('已创建目标',创建的目标)
                #完成态的 edit 改走创建，其它阶段只换陈述
                if 种类=='edit':
                    if 当前 is None:
                        return 目标命令工具.缺少目标('edit')
                    if isinstance(当前.阶段,完成阶段):
                        替换的目标=上下文.goals.创建(调用.智能体,命令.陈述)
                        目标命令工具.提交目标附件(调用)
                        return 目标命令工具.渲染目标('已创建目标',替换的目标)
                    编辑的目标=上下文.goals.编辑(调用.智能体,目标命令工具.视图引用(当前),命令.陈述)
                    目标命令工具.提交目标附件(调用)
                    return 目标命令工具.渲染目标('已更新目标',编辑的目标)
                #暂停和恢复渲染新视图；没有当前目标则报错
                if 种类=='pause':
                    if 当前 is None:
                        return 目标命令工具.缺少目标('pause')
                    return 目标命令工具.渲染目标('已暂停目标',上下文.goals.暂停(调用.智能体,目标命令工具.视图引用(当前)))
                if 种类=='resume':
                    if 当前 is None:
                        return 目标命令工具.缺少目标('resume')
                    return 目标命令工具.渲染目标('已恢复目标',上下文.goals.恢复(调用.智能体,目标命令工具.视图引用(当前)))
                #清除不渲染视图，只确认已经清掉
                if 种类=='clear':
                    if 当前 is None:
                        return 命令成功结果('没有可清除的目标。')
                    上下文.goals.清除(调用.智能体,目标命令工具.视图引用(当前))
                    return 命令成功结果('目标已清除。')
                raise TypeError(f'未知的目标命令：{命令}')
            except 目标错误:
                return 命令失败结果(f'这条命令和当前目标状态不符。运行 /goal 查看可用命令。\n{用法}')
        上下文.commands.登记(
            名称='goal',
            说明='设置或查看长任务的目标',
            处理=处理,
            定义标识=命令定义标识工具.命令定义标识('@deepseek-ai/dsh-command-goal'),
            输入=命令输入('[<objective>|clear|edit <objective>|pause|resume]',True),
        )

__all__=['命令_目标插件']

default=命令_目标插件
