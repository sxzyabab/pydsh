'''一场会话的反馈对话框，以及记下之后和失败时的轻提示'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text,textarea
lazy from ..ui_基础界面组件 import 模态规格,模态样式模块 as 模态模块,模态样式表
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 描边图标工具
lazy from ..ui_基础界面组件 import 组件
lazy from .对话框 import 对话框变了,对话框状态
lazy from .样式_反馈对话框 import 样式模块,所有样式 as 反馈样式表

__all__=['反馈对话框','反馈对话框规格','读对话框规格','所有样式']

反馈类别=(
    'task-result',
    'instruction-following',
    'product-interaction',
    'service-stability',
    'resource-cost',
    'security-privacy-permission',
    'other',
)
警告路径=(
    'M8 14.5C11.5899 14.5 14.5 11.5899 14.5 8C14.5 4.41015 11.5899 1.5 8 1.5C4.41015 1.5 1.5 4.41015 1.5 8C1.5 11.5899 4.41015 14.5 8 14.5Z',
    'M8 4.29199V9.79199',
    'M8 10.708V11.708',
)
所有样式=[*模态样式表,*反馈样式表]


@数据类(frozen=True)
class 反馈对话框规格:
    '''反馈对话框份额的只读形状。渲染只读这里。
    读取状态是零参读数，交回一份对话框状态。
    编辑、提交、关闭、退役轻提示都是控制器动作。
    '''
    读取状态:可调用
    编辑:可调用
    提交:可调用
    关闭:可调用
    退役轻提示:可调用


def 读对话框规格(属性:object)->反馈对话框规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    对话框控制器、edit、submit、dismiss、dismissToast 任何一个缺席都抛 ValueError。
    页面、window 与其余键不进规格。
    '''
    if type(属性) is not dict:
        raise TypeError('反馈对话框份额必须是 dict')
    必需=(
        '对话框控制器',
        'edit',
        'submit',
        'dismiss',
        'dismissToast',
    )
    for 键 in 必需:
        if 键 not in 属性:
            raise ValueError('反馈对话框份额缺少 '+键)
    return 反馈对话框规格(
        读取状态=属性['对话框控制器'].读快照,
        编辑=属性['edit'],
        提交=属性['submit'],
        关闭=属性['dismiss'],
        退役轻提示=属性['dismissToast'],
    )


################################ 覆盖层上的对话框 ################################

class 反馈对话框(组件):
    '对话框和两条轻提示。对话框随状态整棵重建，轻提示按序号换代'
    __样式表__=所有样式
    必需份额=(
        '对话框控制器',
        'edit',
        'submit',
        'dismiss',
        'dismissToast',
    )
    __监听事件__=(对话框变了,)#草稿、提交进度与轻提示都在这一条事件上换

    def 子组件(自身)->tuple:
        '成功一句、失败一句。序号或失败码进标识，换代就换一条新的'
        状态=读对话框规格(自身.属性).读取状态()
        失败文=自身.失败文(状态.失败码)
        if 失败文 is None:
            if 状态.轻提示<=0:
                return ()
            return (('确认'+str(状态.轻提示),吐司,{
                'text':'感谢你的反馈',
                'tone':'success',
            }),)
        return (('失败'+str(状态.失败码),吐司,{
            'text':失败文,
            'icon':描边图标工具.描边图标({},'0 0 16 16',list(警告路径)),
            'holdMs':6000,
        }),)

    def 渲染(自身)->object:
        '对话框与轻提示的坑。根不占布局'
        状态=读对话框规格(自身.属性).读取状态()
        根子=[]
        if 状态.目标 is not None:
            规格=模态规格.从份额({
                'open':True,
                'title':'提交反馈',
                'closeLabel':'关闭',
                'onClose':自身.点击_关闭按钮,
                'class':'反馈框',
                'children':自身.对话框内容(状态),
                'footer':自身.提交钮(状态),
            })
            根子.append(div({'class':'root','data-dsh-css':模态模块},
                *规格.拼对话框(自身.点击_关闭按钮)))
        if 自身.失败文(状态.失败码) is None:
            if 状态.轻提示>0:
                坑=自身.取坑('确认'+str(状态.轻提示))
                if 坑 is not None:
                    根子.append(坑)
        else:
            坑=自身.取坑('失败'+str(状态.失败码))
            if 坑 is not None:
                根子.append(坑)
        return span({'style':'display:contents'},*根子)

    def 点击_关闭按钮(自身,_事件:object=None):
        '关闭钮与遮罩上的关闭都走控制器'
        读对话框规格(自身.属性).关闭()

    def 对话框内容(自身,状态:对话框状态)->list:
        '分类钮与详情框。详情框带着这一轮草稿，提交途中只读'
        分类钮列=[]
        for 类别 in 反馈类别:
            选中=状态.分类==类别
            if 类别=='task-result':
                类别文='任务结果'
            elif 类别=='instruction-following':
                类别文='指令理解与遵循'
            elif 类别=='product-interaction':
                类别文='产品功能与交互'
            elif 类别=='service-stability':
                类别文='稳定性和速度'
            elif 类别=='resource-cost':
                类别文='资源使用与费用'
            elif 类别=='security-privacy-permission':
                类别文='安全隐私与权限'
            else:
                类别文='其他'
            分类钮列.append(button({
                'type':'button',
                'class':'chip chipActive' if 选中 else 'chip',
                'data-dsh-css':样式模块,
                'aria-pressed':'true' if 选中 else 'false',
                'disabled':状态.提交中,
                '被点击时':自身.点击_分类选项(类别,选中),
            },类别文))
        分类盒=div({
            'class':'categories',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':'反馈分类',
        },*分类钮列)
        详情框=textarea({
            'class':'detail',
            'data-dsh-css':样式模块,
            'aria-label':'反馈详情',
            'placeholder':'填写详情以帮助我们改进体验，提交内容会包括当前对话的日志',
            'readonly':状态.提交中,
            '输入中时':自身.改正文,
        },text(状态.正文))
        return [分类盒,详情框]

    def 提交钮(自身,状态:对话框状态)->object:
        '页脚上的提交按钮。提交途中换成进行中的字并禁用'
        文字='正在提交…' if 状态.提交中 else '提交'
        return button({
            'type':'button',
            'class':'submit',
            'data-dsh-css':样式模块,
            'disabled':状态.提交中,
            '被点击时':自身.点击_提交按钮,
        },文字)

    def 点击_分类选项(自身,类别:str,已选中:bool)->可调用:
        '再点已选中的分类就清掉'

        def 处理(_事件:object=None):
            if 已选中 is True:
                读对话框规格(自身.属性).编辑({'category':None})
            else:
                读对话框规格(自身.属性).编辑({'category':类别})

        return 处理

    def 点击_提交按钮(自身,_事件:object=None):
        '提交当前草稿'
        读对话框规格(自身.属性).提交()

    def 改正文(自身,事件:object):
        '把输入框里的文字交回草稿'
        读对话框规格(自身.属性).编辑({'text':事件.target.value})

    def 失败文(自身,码:str|None)->str|None:
        '失败码对应的中文句。没有失败码时 None'
        if 码 is None:
            return None
        if 码=='version-conflict':
            return '这条反馈已在别处改动，已显示最新状态'
        if 码=='note-too-large':
            return '描述太长，请缩短后再提交'
        return '反馈保存失败'

    def 拆除(自身):
        '屏幕上的确认序号退役回存储。吐司不读到点回调，重挂后同一条会再出现'
        规格=读对话框规格(自身.属性)
        序号=规格.读取状态().轻提示
        super().拆除()
        if 序号>0:
            规格.退役轻提示(序号)
