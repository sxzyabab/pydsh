'侧栏上的桌面更新提示。宽栏是一颗按钮，折叠栏是一个提示点'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,span
lazy from ..ui_基础界面组件 import 具名图标,描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .桌面更新 import 桌面更新变了
lazy from .样式_桌面更新指示器 import 样式模块,所有样式

__all__=[
    '桌面更新指示','桌面更新角标','所有样式',
]

忙阶段=('checking','downloading','verifying','installing')
重试文字='重试更新'


@数据类(frozen=True)
class 更新提示:
    '一条更新状态要显示的按钮字与悬停文'
    标签:str
    详情:str


class 桌面更新规格工具:
    '桌面更新指示与角标的呈现读取'

    @staticmethod
    def 更新说明(状态:dict)->更新提示:
        '''按阶段取可见字和提示。状态是宿主推来的呈现，只在这里读一次。
        percent 缺席或为 None 时按 0 显示百分比，version 缺席或为 None 时没有版本。
        failure 缺席或不认得时按 install 的失败说明。
        '''
        阶段=状态['phase']
        百分=状态.get('percent')
        if 百分 is None:
            百分=0
        版本=状态.get('version')
        if 阶段=='idle':
            标签=''
        elif 阶段=='checking':
            标签='正在检查更新…'
        elif 阶段=='available':
            标签='新版本'
        elif 阶段=='downloading':
            标签=f'{百分}%'
        elif 阶段=='verifying':
            标签='正在校验更新文件…'
        elif 阶段=='installing':
            标签='正在准备重启…'
        elif 阶段=='ready':
            标签='安装并重启'
        else:
            标签=重试文字
        #检查、校验、安装这三阶段的悬停用版本号，没有版本就用按钮字
        if 阶段=='checking' or 阶段=='verifying' or 阶段=='installing':
            详情=标签 if 版本 is None else 版本
            return 更新提示(标签=标签,详情=详情)
        if 阶段=='error':
            种类=状态.get('failure')
            if 种类=='check':
                详情='检查更新失败，请稍后重试。'
            elif 种类=='check-network':
                详情='检查更新失败，请检查网络连接后重试。'
            elif 种类=='download':
                详情='下载更新失败，请重试。'
            elif 种类=='download-network':
                详情='下载更新失败，请检查网络连接后重试。'
            elif 种类=='install':
                详情='安装更新失败，请稍后重试。'
            elif 种类=='install-network':
                详情='安装更新失败，请检查网络连接后重试。'
            elif 种类=='stop-failed':
                详情='未能安全停止任务，更新尚未安装，请稍后重试。'
            elif 种类=='tasks-changed':
                详情='有新任务开始运行，请重新确认是否停止任务并更新。'
            elif 种类=='tasks-unavailable':
                详情='无法确认任务状态，请在工作区就绪后重试更新。'
            else:
                详情='安装更新失败，请稍后重试。'
            return 更新提示(标签=标签,详情=详情)
        if 阶段=='downloading' and 版本 is not None:
            return 更新提示(
                标签=标签,
                详情=f'正在下载更新：{百分}%\n目标版本：{版本}',
            )
        if 版本 is None:
            详情=标签
        else:
            详情=f'{标签}：{版本}'
        return 更新提示(标签=标签,详情=详情)

    @staticmethod
    def 读呈现(状态:object)->object:
        '桌面更新快照里的呈现。没收到状态时是 None'
        return 状态.呈现

    @staticmethod
    def 读阶段(呈现:object)->object:
        '呈现里的阶段。没有呈现或没有阶段时是 None'
        if type(呈现) is not dict:
            return None
        if 'phase' not in 呈现:
            return None
        return 呈现['phase']

    @staticmethod
    def 读桌面更新规格(属性:dict)->桌面更新规格:
        '''外部份额只在这里读一次。
        view 是桌面更新存储的快照；呈现为 None 表示还没有状态，
        失败只有 True 才算失败，打开中只有 True 才算正在打开，
        忙阶段里的阶段与打开中都让点击并进同一次动作。
        wide 只有 True 才算宽栏，hidden 为 True 时收起。
        空闲且没失败时不显示。
        '''
        视图=属性['view']
        呈现=桌面更新规格工具.读呈现(视图)
        失败=视图.失败 is True
        阶段=桌面更新规格工具.读阶段(呈现)
        空闲=失败 is False and (呈现 is None or 阶段=='idle')
        显示=属性['wide'] is True
        显示=显示 and 属性['hidden'] is not True
        显示=显示 and 空闲 is False
        if 呈现 is None:
            可见=更新提示(标签=重试文字,详情=重试文字)
        else:
            可见=桌面更新规格工具.更新说明(呈现)
        标签=重试文字 if 失败 else 可见.标签
        提示文=重试文字 if 失败 else 可见.详情
        出错=失败 or 阶段=='error'
        忙=视图.打开中 is True or 阶段 in 忙阶段
        return 桌面更新规格(
            显示=显示,
            标签=标签,
            提示文=提示文,
            出错=出错,
            是否忙碌=忙,
            打开=属性['onOpen'],
        )


@数据类(frozen=True)
class 桌面更新规格:
    '宽栏更新指示这一轮要显示的所有东西'
    显示:bool
    标签:str
    提示文:str
    出错:bool
    是否忙碌:bool
    打开:可调用


class 桌面更新指示(组件):
    '宽栏上的更新状态。忙的时候点击并进同一次动作'
    __样式表__=所有样式
    必需份额=('wide','hidden','view','onOpen')
    __监听事件__=(桌面更新变了,)

    def 渲染(自身)->object:
        '出错是红点，忙是转圈，其余是下载图标，后面接可见字。提示文走 title'
        规格=桌面更新规格工具.读桌面更新规格(自身.属性)
        表={
            'type':'button',
            'class':'indicator',
            'data-dsh-css':样式模块,
            'aria-label':规格.标签,
            'title':规格.提示文,
            '被点击时':自身.点击_更新按钮,
        }
        if 规格.显示 is not True:
            表['hidden']=True
        if 规格.是否忙碌:
            表['aria-disabled']='true'
        if 规格.显示 is not True:
            return button(表)
        if 规格.出错:
            图=span({'class':'errorDot','data-dsh-css':样式模块})
        elif 规格.是否忙碌:
            图=span({'class':'spinner','data-dsh-css':样式模块},
                描边图标集.加载描边({'size':14}))
        else:
            图=具名图标.下载16({'size':14})
        return button(表,
            span({
                'class':'icon',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            },图),
            span({},规格.标签),
        )

    def 点击_更新按钮(自身,_事件:object=None):
        '不忙才打开更新'
        规格=桌面更新规格工具.读桌面更新规格(自身.属性)
        if 规格.是否忙碌:
            return
        规格.打开()


@数据类(frozen=True)
class 角标规格:
    '折叠侧栏角标这一轮要显示的所有东西'
    显示:bool
    标签:str
    提示文:str


class 桌面更新角标(组件):
    '折叠侧栏展开钮上的更新点。连接异常时让位，安装中除外'
    __样式表__=所有样式
    必需份额=('桌面更新','连接状态')
    __监听事件__=(桌面更新变了,)

    def 渲染(自身)->object:
        '一个提示点。标签就是读屏名，收起时用 hidden。提示文走 title'
        属性=自身.属性
        视图=属性['桌面更新'].读快照()
        连接=属性['连接状态']
        呈现=桌面更新规格工具.读呈现(视图)
        失败=视图.失败 is True
        阶段=桌面更新规格工具.读阶段(呈现)
        连接让位=(连接=='disconnected' or 连接=='connecting')
        连接让位=连接让位 and 阶段!='installing'
        空闲=失败 is False and (呈现 is None or 阶段=='idle')
        if 连接让位 or 空闲:
            规格=角标规格(显示=False,标签='',提示文='')
        else:
            if 呈现 is None:
                可见=更新提示(标签=重试文字,详情=重试文字)
            else:
                可见=桌面更新规格工具.更新说明(呈现)
            说明=None
            if 视图.说明 is not None and 视图.说明:
                说明=str(视图.说明)
            if 失败 and 说明 is not None:
                标签=说明
                提示文=说明
            else:
                标签=重试文字 if 失败 else 可见.标签
                提示文=标签 if 失败 else 可见.详情
            规格=角标规格(显示=True,标签=标签,提示文=提示文)
        表={
            'class':'badge',
            'data-dsh-css':样式模块,
            'role':'img',
            'aria-label':规格.标签,
            'title':规格.提示文,
        }
        if 规格.显示 is not True:
            表['hidden']=True
        return span(表)
