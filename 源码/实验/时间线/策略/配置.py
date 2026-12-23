'时间线配置。字段用现有的 schemastery，报告周期在整份对象上再查一次'
from __future__ import annotations
from collections.abc import Callable as 可调用
from ....依赖.schemastery import (
    布尔字段,整数字段,数字字段,字符串字段,列表字段,枚举字段,
    字典字段,数据校验错误,未传参)
from .策略 import (
    分钟毫秒,提示上限,语言选项,进度精度选项,默认报告节奏间隔毫秒,默认报告节奏因子,策略工具)
from .周期 import 报告节奏,一天毫秒
from .默认 import 默认文案

__all__=['配置','实时配置']


class 时间线配置字段(字典字段):
    '字段各自合法之后，还要求周期严格递增并且不超过七天'
    def 校验数据(自身,数据:object=未传参):
        '空的推理力度当成没写。周期用缺席时的默认值一起算'
        if isinstance(数据,dict) and 数据.get('reportReasoningEffort') is None and 'reportReasoningEffort' in 数据:
            数据=dict(数据)
            del 数据['reportReasoningEffort']
        super().校验数据(数据)
        间隔=自身.获取值(数据,'intervalMs',自身)
        因子=自身.获取值(数据,'rollupFactors',自身)
        if not 报告节奏(间隔,tuple(因子)).合法():
            raise 数据校验错误('时间线报告周期必须递增，并且不超过七天')

    @staticmethod
    def 获取值(数据:dict,键:str,模式:时间线配置字段)->object:
        '缺席时用字段上声明的默认值，好让周期检查看见最终配置'
        if 键 in 数据:
            return 数据[键]
        return 模式.字典结构[键].默认值

    @staticmethod
    def 构建默认()->时间线配置字段:
        '装载器按这张结构补默认值'
        return 时间线配置字段(字典结构={
            'reportsEnabled':布尔字段(
                默认值=True,
                描述='生成新的区间报告。关掉之后已经保存的报告还在。',
            ),
            'intervalMs':整数字段(
                最小=分钟毫秒,最大=一天毫秒,
                默认值=默认报告节奏间隔毫秒,
                描述='两份报告之间至少经过的毫秒，不少于一分钟。恢复后补报过期的工作。',
            ),
            'rollupFactors':列表字段(
                数字字段(最小=1,最大=10080),最大数量=4,
                默认值=list(默认报告节奏因子),
                描述='逐层变长的周期比。可以是小数。',
            ),
            'language':枚举字段(
                *语言选项,默认值='ui',
                描述='只影响任务树正文和后台摘要。',
            ),
            'progressDecimals':枚举字段(
                *进度精度选项,默认值=2,
                描述='进度显示的小数位数，从 0 到 3。',
            ),
            'segmentedProgress':布尔字段(
                默认值=True,
                描述='进度条按完成、进行、待开始或暂停、阻塞分段。',
            ),
            'allowTodo':布尔字段(
                默认值=False,
                描述='预设里本来就有待办时，仍允许使用待办。',
            ),
            'autoOpenSidebar':布尔字段(
                默认值=True,
                描述='会话里出现第一棵任务树时打开侧栏。',
            ),
            'reminderIterations':整数字段(
                最小=1,默认值=24,
                描述='多少步没有成功的任务更新之后提醒。',
            ),
            'maxTasks':整数字段(最小=1,最大=1000,默认值=500),
            'maxTrees':整数字段(最小=1,最大=100,默认值=30),
            'maxConcurrent':整数字段(最小=1,最大=8,默认值=2),
            'timeoutMs':整数字段(最小=1,最大=600000,默认值=120000),
            'maxResponseBytes':整数字段(最小=1,最大=1048576,默认值=65536),
            'reportMaxTokens':整数字段(
                最小=1,最大=32768,默认值=4096,
                描述='一份报告回复里的模型令牌上限。',
            ),
            'reportReasoningEffort':字符串字段(
                最大长度=64,可空=True,
                描述='报告模型支持的可选推理力度标识。',
            ),
            'taskPrompt':字符串字段(
                最大长度=提示上限,默认值=默认文案['taskPrompt'],
                描述='写在 timeline_tasks 工具说明里，不加进系统提示。',
            ),
            'summaryPrompt':字符串字段(
                最小长度=1,最大长度=提示上限,默认值=默认文案['summaryPrompt'],
                描述='区间摘要和逐层汇总都用。输出仍要带 progress、uncertainties、userActions。',
            ),
            'levelPrompts':列表字段(
                字符串字段(最大长度=提示上限),最大数量=5,默认值=[],
                描述='每一层可以再加一段要求，叠在总要求上面。',
            ),
        })


配置=时间线配置字段.构建默认()


class 实时配置:
    '每次读取都向当前设置源要那份字典，避免把易变设置拷成快照'
    def __init__(自身,输入源:可调用,读取语言:可调用):
        '输入源是返回已补默认值的配置字典的零参函数'
        自身.输入源=输入源
        自身.读取语言=读取语言

    def _读(自身,键:str)->object:
        '缺键就失败，不拿另一个值顶上'
        输入=自身.输入源()
        if 键 not in 输入:
            raise KeyError(键)
        return 输入[键]

    @property
    def 报告启用(自身)->bool:
        '是否还要生成新的区间报告'
        return 自身._读('reportsEnabled')

    @property
    def 间隔毫秒(自身)->int:
        '两份报告之间至少经过的毫秒'
        return 自身._读('intervalMs')

    @property
    def 汇总因子(自身)->list:
        '逐层周期比。返回副本，避免调用方改到配置'
        return list(自身._读('rollupFactors'))

    @property
    def 语言(自身)->str:
        '任务树和摘要的语言，ui 表示跟随界面'
        return 自身._读('language')

    @property
    def 界面语言(自身)->str:
        '当前界面语言收成模型输出语言'
        return 策略工具.界面语言(自身.读取语言())

    @property
    def 进度小数(自身)->int:
        '进度显示的小数位数'
        return 自身._读('progressDecimals')

    @property
    def 允许待办(自身)->bool:
        '预设里的待办是否继续可用'
        return 自身._读('allowTodo')

    @property
    def 自动打开侧栏(自身)->bool:
        '第一棵任务树出现时是否打开侧栏'
        return 自身._读('autoOpenSidebar')

    @property
    def 提醒步数(自身)->int:
        '多少步没有任务更新之后提醒'
        return 自身._读('reminderIterations')

    @property
    def 任务上限(自身)->int:
        '一棵树里最多多少任务'
        return 自身._读('maxTasks')

    @property
    def 树上限(自身)->int:
        '一个会话里最多多少棵树'
        return 自身._读('maxTrees')

    @property
    def 并发上限(自身)->int:
        '同时最多几份报告请求'
        return 自身._读('maxConcurrent')

    @property
    def 超时毫秒(自身)->int:
        '一份报告请求最多等多久'
        return 自身._读('timeoutMs')

    @property
    def 响应字节上限(自身)->int:
        '一份报告回复最多收多少字节'
        return 自身._读('maxResponseBytes')

    @property
    def 摘要提示(自身)->str:
        '所有层级共用的报告要求'
        return 自身._读('summaryPrompt')

    @property
    def 任务提示(自身)->str:
        '写在任务工具说明里的写作要求'
        return 自身._读('taskPrompt')

    @property
    def 报告令牌上限(自身)->int:
        '一份报告回复的令牌上限'
        return 自身._读('reportMaxTokens')

    @property
    def 报告推理力度(自身)->str|None:
        '没写就是没有。空字符串也算写了'
        输入=自身.输入源()
        if 'reportReasoningEffort' not in 输入:
            return None
        return 输入['reportReasoningEffort']

    @property
    def 层级提示(自身)->list:
        '每一层额外的报告要求'
        return list(自身._读('levelPrompts'))
