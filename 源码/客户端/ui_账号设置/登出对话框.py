'退出登录前按当前任务影响确认'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,h2,p,元素
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import (
    模态规格,模态样式模块 as 模态模块,模态样式表,
)
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_登录对话框 import 样式模块,所有样式 as 登出款式

__all__=['登出对话框','登出对话框规格','登出对话框规格工具','所有样式']

所有样式=[*模态样式表,*登出款式]


@数据类(frozen=True)
class 登出对话框规格:
    '''退出确认这一轮的只读形状。
    running 为 unknown 时说明按无法确认写；
    running 其它真值时按有任务在跑写；
    running 缺席或为假时按空闲写；
    signOut、close 缺席或不可调用时没有对应动作。
    '''
    影响:object=None
    退出:object=None
    关闭:object=None


class 登出对话框规格工具:
    '登出对话框份额的读取'

    @staticmethod
    def 读登出对话框规格(属性:dict)->登出对话框规格:
        '外部份额只在这里读一次，渲染只读字段'
        退出=属性['signOut'] if 'signOut' in 属性 else None
        if 退出 == None or not callable(退出):
            退出=None
        关闭=属性['close'] if 'close' in 属性 else None
        if 关闭 == None or not callable(关闭):
            关闭=None
        return 登出对话框规格(
            影响=属性['running'] if 'running' in 属性 else None,
            退出=退出,
            关闭=关闭,
        )


class 登出对话框(组件):
    '按查不到、正在跑或空闲显示不同说明'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '忙与失败留在实例上'
        super().__init__(属性)
        自身.忙=False
        自身.失败了=False

    def 渲染(自身)->元素:
        '遮罩与对话框。忙与失败只影响按钮与提示，整棵每轮重建'
        规格=登出对话框规格工具.读登出对话框规格(自身.属性)
        框规格=模态规格.从份额({
            'open':True,
            'headless':True,
            'title':'退出登录',
            'class':'dialog',
            'onClose':自身.点击_关闭按钮,
        })
        return div({'class':'root','data-dsh-css':模态模块},
            *框规格.拼对话框(自身.点击_关闭按钮,
                自身.内容描述(规格),自身.动作描述()))

    def 说明文(自身,规格:登出对话框规格)->str:
        '按任务影响选说明'
        影响=规格.影响
        if 影响=='unknown':
            return '暂时无法确认任务状态。退出登录可能会中断使用此账号的任务，是否继续？'
        if 影响:
            return '当前有进程正在执行中，点击“退出登录”，将会打断进程，是否即刻退出登录？'
        return '退出登录不会丢失任何数据，你仍可以登录此账号。'

    def 内容描述(自身,规格:登出对话框规格)->元素:
        '标题、关闭钮与说明。失败时多一行提示'
        子=[
            div({'data-dsh-css':样式模块,'class':'header'},
                h2({'data-dsh-css':样式模块,'class':'title'},'退出登录'),
                button({
                    'data-dsh-css':样式模块,
                    'class':'close',
                    'type':'button',
                    'aria-label':'关闭',
                    'disabled':自身.忙,
                    '被点击时':自身.点击_关闭按钮,
                },描边图标集.关闭描边({'size':14})),
            ),
            p({'data-dsh-css':样式模块,'class':'description'},自身.说明文(规格)),
        ]
        if 自身.失败了:
            子.append(p({
                'data-dsh-css':样式模块,
                'class':'description',
                'role':'alert',
            },'操作未完成，请重试。'))
        return div({'data-dsh-css':样式模块,'class':'content'},*子)

    def 动作描述(自身)->元素:
        '取消与退出登录。忙时两颗都禁用'
        return div({'data-dsh-css':样式模块,'class':'actions'},
            按钮(
                子节点='取消',
                变体='outline',
                附加类='secondaryButton',
                禁用=自身.忙,
                按下=自身.点击_关闭按钮,
                额外属性={'data-dsh-css':样式模块},
            ),
            按钮(
                子节点='退出登录',
                变体='primary',
                附加类='primaryButton',
                禁用=自身.忙,
                按下=自身.确认,
                额外属性={'data-dsh-css':样式模块},
            ),
        )

    def 点击_关闭按钮(自身,_事件:object=None):
        '忙的时候不能关'
        if 自身.忙:
            return
        规格=登出对话框规格工具.读登出对话框规格(自身.属性)
        if 规格.关闭 is not None:
            规格.关闭()

    def 确认(自身,_事件:object=None):
        '退出成功后关闭。失败留在框里'
        自身.忙=True
        自身.失败了=False
        自身.刷新()
        try:
            规格=登出对话框规格工具.读登出对话框规格(自身.属性)
            if 规格.退出 is not None:
                规格.退出()
            if 规格.关闭 is not None:
                规格.关闭()
        except Exception:
            自身.失败了=True
        finally:
            自身.忙=False
            自身.刷新()
