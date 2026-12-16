'选中任务的已保存运行记录。构造时读第一页，之后由按钮再读'
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,div,footer,h3,p,section,span,text,time
from ...ui_基础界面组件 import 按钮
from ...ui_基础界面组件 import 状态点标记
from ...ui_基础界面组件 import 图标警告16,图标信息描边常规
from ...ui_基础界面组件 import path,svg
from ...ui_基础界面组件 import 组件
from ..日程.日程格式 import 格式化下次运行
from ..选择器.目录反馈 import 空态块
from ..样式_任务管理页 import 样式模块,所有样式 as 任务管理页样式表

__all__=[
    '投递历史','加载失败信息','投递摘要','运行记录页','投递历史规格',
    '读投递历史规格','所有样式',
]

所有样式=任务管理页样式表
一页条数=20
时钟路径=(
    'M8 14C11.3137 14 14 11.3137 14 8C14 4.68629 11.3137 2 8 2C4.68629 2 2 4.68629 2 8C2 11.3137 4.68629 14 8 14Z',
    'M8 4.31V8.46L11 10.08',
)


@数据类(frozen=True)
class 加载失败信息:
    '一次加载失败：给用户看的话、从哪一页重试、按钮写什么'
    说明:str
    之前:str|None
    按钮文字:str


@数据类(frozen=True)
class 投递摘要:
    '一条运行记录在判重里的最小字段'
    标识:str|None
    计划于:str|None
    提示:str|None


@数据类(frozen=True)
class 运行记录页:
    '记录表为摘要元组。缺席时保留与游标为 None，已清理为 False'
    记录表:tuple
    保留天数:int|None
    保留条数:int|None
    下一页游标:str|None
    更早记录已清理:bool


@数据类(frozen=True)
class 投递历史规格:
    '这一轮要读的任务标识与取数回调。标识、会话标识、时区缺席时是 None'
    标识:object
    会话标识:object
    时区:object
    读记录:可调用


def 读记录摘要(记录):
    '一条运行记录只在这里读一次'
    if type(记录) is not dict:
        raise TypeError('运行记录必须是 dict')
    return 投递摘要(
        标识=记录.get('messageId'),
        计划于=记录.get('scheduledAt'),
        提示=记录.get('prompt'),
    )


def 读记录表(原文):
    '记录表缺席或为 None 时是空元组，否则必须是 list 或 tuple'
    if 原文 is None:
        return ()
    if type(原文) not in (list,tuple):
        raise TypeError('运行记录必须是 list 或 tuple')
    记录表=[]
    for 项 in 原文:
        记录表.append(读记录摘要(项))
    return tuple(记录表)


def 读保留(原文):
    '保留规则缺席或不是 dict 时，天数与条数都没有'
    if type(原文) is not dict:
        return None,None
    if 'days' in 原文:
        天数=原文['days']
    else:
        天数=None
    if 'records' in 原文:
        条数=原文['records']
    else:
        条数=None
    return 天数,条数


def 读投递历史规格(属性):
    '''份额只在这里读一次。
    id、sessionId、timeZone 缺席时是 None。
    loadHistory 缺席时抛 KeyError，宿主必须给。
    '''
    if type(属性) is not dict:
        raise TypeError('投递历史份额必须是 dict')
    标识=None
    if 'id' in 属性:
        标识=属性['id']
    会话标识=None
    if 'sessionId' in 属性:
        会话标识=属性['sessionId']
    时区=None
    if 'timeZone' in 属性:
        时区=属性['timeZone']
    return 投递历史规格(
        标识=标识,
        会话标识=会话标识,
        时区=时区,
        读记录=属性['loadHistory'],
    )


def 画钟(尺寸,附加类=None):
    '一像素描边时钟的描述'
    属性={
        'width':str(尺寸),
        'height':str(尺寸),
        'viewBox':'0 0 16 16',
        'fill':'none',
        'aria-hidden':'true',
        'stroke-width':'1',
    }
    if 附加类 is not None:
        属性['class']=附加类
    路=[]
    for 数据 in 时钟路径:
        路.append(path({'d':数据,'stroke':'currentColor'}))
    return svg(属性,*路)


class 投递历史(组件):
    '记录列表。构造时读第一页，加载更多与重试都走 加载'
    __样式表__=任务管理页样式表
    必需份额=('loadHistory',)

    def __init__(自身,属性=None,**关键字参数):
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

    def 渲染(自身):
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

    def 计算滚动区(自身,当前页,有记录):
        '加载空态、失败、空列表与记录区，按这一页拼'
        滚动区内容=[]
        if 自身.请求进行中 and not 有记录:
            滚动区内容.append(自身.计算加载空态())
        if 自身.加载失败 is not None:
            滚动区内容.extend(自身.计算失败区(有记录))
        if 自身.请求进行中 is not True and 自身.加载失败 is None:
            if 当前页 is not None and len(当前页.记录表)==0:
                滚动区内容.append(空态块(画钟(24),h3({},'暂无任务运行记录')))
        if 当前页 is not None:
            滚动区内容.extend(自身.计算记录区(当前页))
        return 滚动区内容

    def 计算加载空态(自身):
        '第一页还没回来'
        return 空态块(状态点标记(状态='ongoing'),说明='正在加载任务运行记录…')

    def 计算失败区(自身,有记录):
        '失败时用通知条或整块空态'
        说明=自身.加载失败.说明
        按钮文字=自身.加载失败.按钮文字

        def 再试(事件=None,之前=自身.加载失败.之前):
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
                },图标警告16({'size':24})),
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

    def 计算记录区(自身,当前页):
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
                },text(格式化下次运行(计划于,时区))),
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
            },画钟(16),div({'class':'deliveryBody','data-dsh-css':样式模块},
                *正文子节点)))
        if 当前页.下一页游标 is not None and 自身.加载失败 is None:
            def 更多(事件=None,之前=当前页.下一页游标):
                '再读更早的一页'
                自身.加载(之前)
                自身.刷新()

            记录区.append(按钮(
                '加载更多',
                变体='outline',禁用=自身.请求进行中,按下=更多,
            ))
        return 记录区

    def 计算保留脚(自身,当前页,有记录):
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
        },图标信息描边常规({'size':14}))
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

    def 切换保留(自身,事件=None):
        '展开或收起保留规则'
        自身.保留展开=not 自身.保留展开
        自身.刷新()

    def 加载(自身,之前=None):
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
        if 'value' in 结果:
            返回页体=结果['value']
        else:
            返回页体=None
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
        if 'records' in 返回页体:
            记录原文=返回页体['records']
        else:
            记录原文=None
        保留原文=None
        if 'retention' in 返回页体:
            保留原文=返回页体['retention']
        天数,条数=读保留(保留原文)
        if 'nextBefore' in 返回页体:
            下一页=返回页体['nextBefore']
        else:
            下一页=None
        if 'earlierRecordsPruned' in 返回页体:
            已清理=返回页体['earlierRecordsPruned'] is True
        else:
            已清理=False
        新页=运行记录页(
            记录表=读记录表(记录原文),
            保留天数=天数,
            保留条数=条数,
            下一页游标=下一页,
            更早记录已清理=已清理,
        )
        if 之前 is None or 自身.当前页 is None:
            自身.当前页=新页
            return
        #后续页按标识接上还没见过的记录
        见过=set()
        记录列表=list(自身.当前页.记录表)
        for 记录项 in 记录列表:
            见过.add(记录项.标识)
        for 记录项 in 新页.记录表:
            if 记录项.标识 not in 见过:
                见过.add(记录项.标识)
                记录列表.append(记录项)
        自身.当前页=运行记录页(
            记录表=tuple(记录列表),
            保留天数=新页.保留天数,
            保留条数=新页.保留条数,
            下一页游标=新页.下一页游标,
            更早记录已清理=新页.更早记录已清理,
        )

    def 拆除(自身):
        '卸下后忽略晚到的结果'
        自身.加载代数=自身.加载代数+1
        自身.请求进行中=False
        super().拆除()
