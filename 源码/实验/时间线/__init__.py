'时间线插件。一个进程里改会话计划；界面在同包的 ui_ 文件里，包根只装宿主半边'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    样式_时间线,
    策略,
    记录,
    任务,
    协作,
    存储,
    报告,
    工具,
    接入,
    面板,
    详情,
    动作,
    时间,
    外观,
    客户端插件,
)
lazy from .异常 import 时间线错误,时间线插件冲突
lazy from .策略 import 策略,默认,周期
lazy from .策略.策略 import 配置标识
lazy from ...配置.配置 import 设置命名空间工具,设置段工具,设置段钩子
lazy from .策略 import 配置 as 配置模块
lazy from .策略.配置 import 实时配置
lazy from .记录 import 记录,协议
lazy from .任务 import 任务,回执,检查点
lazy from .协作 import 控制,委派
lazy from .协作.委派 import 委派工具
lazy from .存储 import 存储,投影
lazy from .存储.存储 import 时间线存储
lazy from .存储.投影.投影 import 时间线投影
lazy from .报告 import 报告,提示,摘要
lazy from .报告.报告 import 报告安装工具
lazy from .工具 import 工具
lazy from .工具.工具 import 计划工具
lazy from .接入 import 命令,引导,提醒
lazy from .接入.命令 import 命令工具
lazy from .接入.引导 import 引导工具
lazy from .接入.提醒 import 提醒工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '时间线插件',
    '时间线错误','时间线插件冲突',
]


class 时间线插件:
    '给这个组合的智能体装上任务树、报告和侧栏。独立的旧插件还在时拒绝启动'
    依赖=['agents','sessions','sessionProjections','tools','llm','systemPrompt']
    Config=配置模块.时间线配置

    def __init__(自身,上下文:上下文,输入:配置模块.时间线配置):
        '记下上下文与装载器交来的那份配置'
        自身.上下文=上下文
        自身.输入=输入

    def 初始化(自身):
        '登记设置、投影、存储、工具、委派与报告调度'
        上下文=自身.上下文
        输入=自身.输入
        配置=配置模块.时间线配置
        时间线插件.拒绝并存(上下文)

        def 读取语言()->str:
            '任务和报告跟随的界面语言固定为中文'
            return 'zh'

        def 设置语言(语言:object):
            '不再根据区域设置切换语言'
            return None

        实时输入=输入

        def 读取入口()->object:
            '装载器交来的那份配置就是基线'
            return 输入

        def 设置读取源(读取源:object):
            '设置段登记之后，改按设置作用域的当前值读'
            nonlocal 实时输入
            实时输入=读取源

        def 当前实时输入()->object:
            '实时配置每次读取都问这里'
            return 实时输入

        def 变更时():
            '时间线没有需要按设置重建的派生对象'
            return None

        设置段工具.安装设置段(上下文,设置命名空间工具.设置命名空间(配置标识),配置,输入,设置段钩子(设置读取源,变更时))

        实时=实时配置(当前实时输入,读取语言)
        读取=时间线投影.登记(上下文)
        时间线存储(上下文,读取,实时,设置语言)
        计划工具.安装(上下文,实时,上下文.timeline)
        拥有=委派工具.计划归属(上下文)
        委派工具.安装委派(上下文,拥有)
        命令工具.安装(上下文,上下文.timeline)
        引导工具.安装(上下文,实时,上下文.timeline,拥有)
        提醒工具.安装(上下文,实时,上下文.timeline,拥有)
        报告安装工具.安装(上下文,实时,上下文.timeline,拥有,时间线插件.建报告槽位(上下文))

    @staticmethod
    def 建报告槽位(上下文:上下文)->object:
        '为时间线报告声明辅助模型任务。默认跟随辅助模型并继承共用力度'
        from ...模型后端.辅助模型 import 辅助模型工具,任务声明
        return 辅助模型工具.绑定槽位(上下文,任务声明(
            'timeline-report','时间线报告','auxiliary','inherit',
            'auxiliary-model-timeline-report',
        ))

    @staticmethod
    def 拒绝并存(上下文:上下文):
        '旧的独立时间线插件还启用时，实验版不能再挂一份'
        加载器=getattr(上下文,'加载器',None)
        if 加载器 is None:
            加载器=上下文.获取服务('loader',False)
        if 加载器 is None or not hasattr(加载器,'entries'):
            return
        for 条目 in 加载器.entries():
            if 条目.已禁用:
                continue
            名字=条目.选项.get('name') or ''
            if 名字.startswith('cordis:'):
                名字=名字[len('cordis:'):]
            if 名字=='@magolor/dsh-timeline':
                raise 时间线插件冲突('启用实验时间线之前，先关掉独立的时间线插件。')

default=时间线插件
