'选中任务的已保存运行记录。构造时读第一页，之后由按钮再读'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,footer,h3,p,section,span,text,time,元素
lazy from ...ui_基础界面组件 import 按钮
lazy from ...ui_基础界面组件 import 状态点标记
lazy from ...ui_基础界面组件 import 具名图标,描边图标集
lazy from ...ui_基础界面组件 import 组件
lazy from ....工具.值 import 解析数据类,字段
lazy from ..日程.日程格式 import 日程格式工具
lazy from ..任务.任务管理图标 import 时钟图标
lazy from ..选择器.目录反馈 import 空态块
lazy from ..样式_任务管理页 import 样式模块,所有样式 as 任务管理页样式表

__all__=[
    '投递历史','加载失败信息','投递摘要','运行记录页','投递历史规格',
    '读投递历史规格','所有样式',
]

所有样式=任务管理页样式表
一页条数=20


@数据类(frozen=True)
class 加载失败信息:
    '一次加载失败：给用户看的话、从哪一页重试、按钮写什么'
    说明:str
    之前:str|None
    按钮文字:str


@解析数据类(错误=TypeError)
class 投递摘要:
    '一条运行记录在列表里的字段。记录本身是宿主落盘数据，这里只留要画的三项'
    标识:str|None=字段(键名='messageId',默认值=None)
    计划于:str|None=字段(键名='scheduledAt',默认值=None)
    提示:str|None=字段(键名='prompt',默认值=None)

    @classmethod
    def 从记录(类,记录:object)->投递摘要:
        '一条运行记录只在这里按存储键读一次'
        if type(记录) is not dict:
            raise TypeError('运行记录必须是 dict')
        有效={}
        for 键名 in ('messageId','scheduledAt','prompt'):
            if 键名 in 记录:
                有效[键名]=记录[键名]
        return 类.解析(有效)


@解析数据类(错误=TypeError)
class 运行记录页:
    '一页运行记录。记录表为摘要元组，缺席时保留与游标为 None，已清理为 False'
    记录表:tuple[投递摘要,...]=字段(键名='records')
    保留天数:int|None=字段(键名='retentionDays')
    保留条数:int|None=字段(键名='retentionRecords')
    下一页游标:str|None=字段(键名='nextBefore')
    更早记录已清理:bool=字段(键名='earlierRecordsPruned')

    @classmethod
    def 从页体(类,页体:dict)->运行记录页:
        '把宿主交回的页体读成这一页。记录表缺席或为 None 时是空元组'
        if 'records' in 页体:
            记录原文=页体['records']
        else:
            记录原文=None
        if 记录原文 is None:
            记录表=[]
        elif type(记录原文) not in (list,tuple):
            raise TypeError('运行记录必须是 list 或 tuple')
        else:
            记录表=[投递摘要.从记录(项).转字典() for 项 in 记录原文]
        天数,条数=类.读保留(页体['retention'] if 'retention' in 页体 else None)
        return 类.解析({
            'records':记录表,
            'retentionDays':天数,
            'retentionRecords':条数,
            'nextBefore':页体['nextBefore'] if 'nextBefore' in 页体 else None,
            'earlierRecordsPruned':页体['earlierRecordsPruned'] is True if 'earlierRecordsPruned' in 页体 else False,
        })

    @staticmethod
    def 读保留(原文:object)->tuple:
        '保留规则缺席或不是 dict 时，天数与条数都没有'
        if type(原文) is not dict:
            return None,None
        天数=原文['days'] if 'days' in 原文 else None
        条数=原文['records'] if 'records' in 原文 else None
        return 天数,条数

    def 接上(自身,新页:运行记录页)->运行记录页:
        '后续页按标识接上还没见过的记录。保留规则与游标用新页的'
        见过=set()
        记录列表=list(自身.记录表)
        for 记录项 in 记录列表:
            见过.add(记录项.标识)
        for 记录项 in 新页.记录表:
            if 记录项.标识 not in 见过:
                见过.add(记录项.标识)
                记录列表.append(记录项)
        return 运行记录页(
            记录表=tuple(记录列表),
            保留天数=新页.保留天数,
            保留条数=新页.保留条数,
            下一页游标=新页.下一页游标,
            更早记录已清理=新页.更早记录已清理,
        )


@数据类(frozen=True)
class 投递历史规格:
    '这一轮要读的任务标识与取数回调。标识、会话标识、时区缺席时是 None'
    标识:object
    会话标识:object
    时区:object
    读记录:可调用


def 读投递历史规格(属性:object)->投递历史规格:
    '''份额只在这里读一次。
    id、sessionId、timeZone 缺席时是 None。
    loadHistory 缺席时抛 KeyError，宿主必须给。
    '''
    if type(属性) is not dict:
        raise TypeError('投递历史份额必须是 dict')
    return 投递历史规格(
        标识=属性['id'] if 'id' in 属性 else None,
        会话标识=属性['sessionId'] if 'sessionId' in 属性 else None,
        时区=属性['timeZone'] if 'timeZone' in 属性 else None,
        读记录=属性['loadHistory'],
    )


class 投递历史(组件):
    '记录列表。构造时读第一页，加载更多与重试都走 加载'
    __样式表__=任务管理页样式表
    必需份额=('loadHistory',)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存分页与保留展开。第一页在这一步就读'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.当前页=None
        自身.请求进行中=False
        自身.加载失败=None
        自身.保留展开=False
        自身.加载代数=0
        自身.加载()

    def 渲染(自身)->元素:
        '整块记录列表。忙碌态写在根属性上，每轮按当前状态重写'
        当前页=自身.当前页
        有记录=当前页 is not None and len(当前页.记录表)>0
        子节点列=[div({'class':'detailScroll','data-dsh-css':样式模块},
            *自身.计算滚动区(当前页,有记录))]
        保留脚=自身.计算保留脚(当前页,有记录)
        if 保留脚 is not None:
            子节点列.append(保留脚)
        return div({
            'class':'deliveryHistory',
            'data-dsh-css':样式模块,
            'aria-busy':'true' if 自身.请求进行中 else 'false',
        },*子节点列)

    def 计算滚动区(自身,当前页:运行记录页|None,有记录:bool)->list:
        '加载空态、失败、空列表与记录区，按这一页拼'
        滚动区内容=[]
        if 自身.请求进行中 and not 有记录:
            滚动区内容.append(自身.计算加载空态())
        if 自身.加载失败 is not None:
            滚动区内容.extend(自身.计算失败区(有记录))
        if 自身.请求进行中 is not True and 自身.加载失败 is None:
            if 当前页 is not None and len(当前页.记录表)==0:
                滚动区内容.append(空态块(时钟图标(24),h3({},'暂无任务运行记录')))
        if 当前页 is not None:
            滚动区内容.extend(自身.计算记录区(当前页))
        return 滚动区内容

    def 计算加载空态(自身)->空态块:
        '第一页还没回来'
        return 空态块(状态点标记(状态='ongoing'),说明='正在加载任务运行记录…')

    def 计算失败区(自身,有记录:bool)->list:
        '失败时用通知条或整块空态'
        说明=自身.加载失败.说明
        按钮文字=自身.加载失败.按钮文字

        def 再试(事件:object|None=None,之前:str|None=自身.加载失败.之前):
            '按失败时的游标再读'
            自身.加载(之前)
            自身.刷新()

        if 有记录:
            return [
                div({'class':'notice','data-dsh-css':样式模块},
                    p({'role':'alert'},说明),
                    按钮(按钮文字,变体='outline',尺寸='sm',按下=再试),
                ),
            ]
        return [
            空态块(
                span({
                    'class':'emptyGlyph',
                    'data-dsh-css':样式模块,
                },具名图标.警告16({'size':24})),
                p({
                    'class':'emptyTitle',
                    'data-dsh-css':样式模块,
                    'role':'alert',
                },说明),
                span({'class':'emptyAction','data-dsh-css':样式模块},
                    按钮(按钮文字,变体='outline',按下=再试)),
                读屏=None,
            ),
        ]

    def 计算记录区(自身,当前页:运行记录页)->list:
        '每条记录一段；还有下一页游标且当前没有失败时挂加载更多'
        时区=None
        if 'timeZone' in 自身.属性:
            时区=自身.属性['timeZone']
        记录区=[]
        for 一条记录 in 当前页.记录表:
            计划于='' if 一条记录.计划于 is None else 一条记录.计划于
            正文子节点=[div({'class':'deliveryHead','data-dsh-css':样式模块},
                time({
                    'class':'deliveryTime',
                    'data-dsh-css':样式模块,
                    'dateTime':计划于,
                },text(日程格式工具.格式化下次运行(计划于,时区))),
            )]
            if 一条记录.提示 is not None:
                #有提示时在时刻下面再接一段正文
                正文子节点.append(p({
                    'class':'savedPrompt',
                    'data-dsh-css':样式模块,
                },一条记录.提示))
            记录区.append(section({
                'class':'delivery',
                'data-dsh-css':样式模块,
                'aria-label':'已保存的任务运行记录',
            },时钟图标(16),div({'class':'deliveryBody','data-dsh-css':样式模块},
                *正文子节点)))
        if 当前页.下一页游标 is not None and 自身.加载失败 is None:
            def 更多(事件:object|None=None,之前:str|None=当前页.下一页游标):
                '再读更早的一页'
                自身.加载(之前)
                自身.刷新()

            记录区.append(按钮(
                '加载更多',
                变体='outline',禁用=自身.请求进行中,按下=更多,
            ))
        return 记录区

    def 计算保留脚(自身,当前页:运行记录页|None,有记录:bool)->元素|None:
        '当前页必有值。有记录、更早已清理、没有下一页、空闲且不失败时才出现'
        if 当前页 is None:
            return None
        显示=(
            有记录
            and 当前页.更早记录已清理
            and 当前页.下一页游标 is None
            and 自身.请求进行中 is not True
            and 自身.加载失败 is None
        )
        if 显示 is not True:
            return None
        #展开后补上保留天数和条数两句
        钮=button({
            'type':'button',
            'class':'retentionInfo',
            'data-dsh-css':样式模块,
            'title':'保留规则',
            'aria-label':'保留规则',
            'aria-expanded':'true' if 自身.保留展开 else 'false',
            '被点击时':自身.切换保留,
        },描边图标集.信息描边({'size':14}))
        脚注列=[div({'class':'retentionLine','data-dsh-css':样式模块},
            span({},'更早的运行记录已清理'),
            钮,
        )]
        if 自身.保留展开:
            天数='' if 当前页.保留天数 is None else str(当前页.保留天数)
            条数='' if 当前页.保留条数 is None else str(当前页.保留条数)
            脚注列.append(div({'class':'retentionRule','data-dsh-css':样式模块},
                p({},'每个任务最多保留近 '+天数+' 天内的 '+条数+' 条运行记录。'),
                p({},'产生新记录时，超出范围的旧记录会自动清理。清理记录不影响任务继续运行。'),
            ))
        return footer({'class':'retentionEnd','data-dsh-css':样式模块},
            *脚注列)

    def 切换保留(自身,事件:object|None=None):
        '展开或收起保留规则'
        自身.保留展开=not 自身.保留展开
        自身.刷新()

    def 加载(自身,之前:str|None=None):
        '一页 20 条。之前是更老一页的游标，缺着时读第一页；已有请求在途时直接返回'
        if 自身.请求进行中:
            return
        #记下这一轮代号并清掉上一轮失败
        自身.请求进行中=True
        自身.加载代数=自身.加载代数+1
        加载代号=自身.加载代数
        自身.加载失败=None
        规格=读投递历史规格(自身.属性)
        请求={
            'id':规格.标识,
            'sessionId':规格.会话标识,
            'limit':一页条数,
        }
        if 之前 is not None:
            请求['before']=之前
        #代号变了就丢掉晚到结果；不是成功页就按缺页、失败码或坏体留下失败
        try:
            结果=规格.读记录(请求)
        except Exception:
            if 加载代号!=自身.加载代数:
                return
            自身.请求进行中=False
            自身.加载失败=加载失败信息(
                说明='无法加载任务运行记录',之前=之前,按钮文字='重试')
            return
        if 加载代号!=自身.加载代数:
            return
        自身.请求进行中=False
        本次失败=加载失败信息(
            说明='无法加载任务运行记录',之前=之前,按钮文字='重试')
        if type(结果) is not dict:
            自身.加载失败=本次失败
            return
        if 'ok' not in 结果 or 结果['ok'] is not True:
            自身.加载失败=本次失败
            return
        返回页体=结果['value'] if 'value' in 结果 else None
        if type(返回页体) is dict and 'code' in 返回页体:
            未找到=返回页体['code']=='schedule_not_found'
            自身.加载失败=加载失败信息(
                说明='任务已不可用' if 未找到 else '记录已更新',
                之前=None,
                按钮文字='重试' if 未找到 else '刷新',
            )
            return
        if type(返回页体) is not dict:
            自身.加载失败=本次失败
            return
        新页=运行记录页.从页体(返回页体)
        if 之前 is None or 自身.当前页 is None:
            自身.当前页=新页
            return
        自身.当前页=自身.当前页.接上(新页)

    def 拆除(自身):
        '卸下后忽略晚到的结果'
        自身.加载代数=自身.加载代数+1
        自身.请求进行中=False
        super().拆除()
