'欢迎内容还没确认时显示预览说明'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .欢迎存储 import 欢迎通知状态,欢迎通知存储
lazy from pywebbridge.元素 import div,p,span
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 模态样式表
lazy from .引导模态 import 引导模态,所有样式 as 引导样式
lazy from .欢迎存储 import (
    欢迎通知变了,欢迎通知阶段,失败阶段,已确认阶段,就绪阶段,保存中阶段,等待阶段,
)
lazy from .样式_欢迎通知 import 样式模块,所有样式 as 欢迎样式

__all__=['欢迎通知','欢迎规格','说明段落','说明动作行']

所有样式=(*欢迎样式,*引导样式,*模态样式表)#引导模态是纯描述，模态与引导那两层的样式要在这里一并交出去

说明段=(
    'DeepSeek Harness 目前的 0.2 版本仍处于预览阶段，还有许多地方需要持续改进和打磨，希望听取广大开发者和用户的反馈建议。现在，新的桌面端面向广泛用户，开发者相关的进阶功能可在配置中开启使用。预计 DeepSeek Harness 的产品功能以及插件 API 都会继续快速迭代、持续演化，并逐渐趋于稳定。',
    '我们期待与全球用户和开发者一起，在开源、可复用、可组合的基础设施之上，共同探索智能上限。欢迎大家用 DeepSeek Harness 将想法变成现实，与社区一起丰富插件生态。',
)


class 说明段落(p):
    '欢迎说明里的一段'

    def __init__(自身,文本:str):
        super().__init__({'data-dsh-css':样式模块},文本)


class 说明动作行(div):
    '页面底部那一行动作'

    def __init__(自身,*子节点:object):
        super().__init__({'class':'actions','data-dsh-css':样式模块},*子节点)


@dataclass(frozen=True)
class 欢迎规格:
    '''欢迎快照的只读形状。
    阶段决定是否显示对话框、是否允许点继续；
    说明段固定为两段。'''
    阶段:欢迎通知阶段=等待阶段()
    说明段:tuple=说明段

    @classmethod
    def 从快照(类,快照:欢迎通知状态|None)->欢迎规格:
        '外部快照只在这里读一次，缺席语义见本类说明'
        if 快照 is None:
            return 类()
        return 类(阶段=快照.阶段)

    def 该显示(自身)->bool:
        '设置域读到了、这一版还没确认，才显示。保存中与失败都要留在屏上'
        if isinstance(自身.阶段,失败阶段):
            return True
        if isinstance(自身.阶段,保存中阶段):
            return True
        return isinstance(自身.阶段,就绪阶段)

    def 保存中(自身)->bool:
        '确认正在写回宿主'
        return isinstance(自身.阶段,保存中阶段)


class 欢迎通知(组件):
    '欢迎内容还没确认时显示预览说明'
    __样式表__=所有样式
    __监听事件__=(欢迎通知变了,)

    def __init__(自身,属性:dict|None=None):
        '只存参数与本地完成状态'
        合并=dict(属性 if 属性 is not None else {})
        super().__init__(合并)
        自身.已结束=False

    def 渲染(自身)->object:
        '未确认且就绪时交出对话框，其余时候交一个不占布局的空壳'
        规格=自身.重读规格()
        if isinstance(规格.阶段,已确认阶段):
            自身.结束()
        if 规格.该显示() is not True:
            return span({'style':'display:contents'})
        #正文：说明段落，保存失败时再加一句错误
        段落=[]
        for 段 in 规格.说明段:
            段落.append(说明段落(段))
        内容=[div({'class':'copy','data-dsh-css':样式模块},*段落)]
        if isinstance(规格.阶段,失败阶段):
            内容.append(p(
                {'class':'error','data-dsh-css':样式模块,'role':'alert'},
                '暂时无法保存确认状态，请重试。',
            ))
        内容.append(说明动作行(按钮(
            子节点='继续',
            变体='primary',
            附加类='primary',
            禁用=规格.保存中(),
            按下=自身.确认,
            额外属性={'data-dsh-css':样式模块},
        )))
        return 引导模态({
            'title':'预览版说明',
            'focusTitle':True,
            'children':内容,
        })

    def 重读规格(自身)->欢迎规格:
        '快照还没读过就先让存储加载一次，再重读'
        快照=自身.快照()
        控制器=自身.控制器()
        if 快照 is None:
            return 欢迎规格()
        if 控制器 is not None and isinstance(快照.阶段,等待阶段):
            控制器.加载()
            快照=自身.快照()
        return 欢迎规格.从快照(快照)

    def 快照(自身)->欢迎通知状态|None:
        '这一轮的欢迎快照'
        控制器=自身.控制器()
        if 控制器 is None:
            return None
        return 控制器.存储.读快照()

    def 控制器(自身)->欢迎通知存储|None:
        '欢迎确认的存储'
        if '控制器' not in 自身.属性:
            return None
        return 自身.属性['控制器']

    def 确认(自身):
        '写上确认。宿主收下了才完成'
        控制器=自身.控制器()
        if 控制器 is None:
            return
        if 控制器.确认() is True:
            自身.结束()
            自身.刷新()

    def 结束(自身):
        '只完成一次'
        if 自身.已结束 is True:
            return
        自身.已结束=True
        完成=自身.属性.get('complete')
        if 完成 is not None:
            完成()
