'挑选与添加工作区。挑选流给浏览区和对话空态共用'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 图标
lazy from ..ui_渲染器 import 页面节点工具
lazy from .树 import 浏览树工具
lazy from ...工作区.工作区 import 工作区列表变了
lazy from ..ui_通用设置 import 槽位变了
lazy from .样式_选择器 import 所有样式
if 仅类型检查:
    from pywebbridge.元素 import 元素

__all__=['工作区挑选流','工作区选择器','默认工作区名']

添加令牌='::add-workspace'#菜单里添加项的内部号
默认工作区名='默认工作区'#自动目录建出来的工作区在界面上叫这个


@数据类(frozen=True)
class 挑选流规格:
    '挑选流这一轮的开关与回调'
    打开:bool
    只添加:bool
    选定:object
    创建:object
    选中:object
    关闭:object
    忙报告:object
    渲染流:object


class 挑选流规格工具:
    '挑选流份额'

    @staticmethod
    def 读挑选流规格(属性:dict)->挑选流规格:
        '只收工作区、目录流和回调。open 与 addOnly 只有 True 才算'
        if type(属性) is not dict:
            raise TypeError('挑选流份额必须是 dict')
        return 挑选流规格(
            打开=属性.get('open') is True,
            只添加=属性.get('addOnly') is True,
            选定=属性.get('selectedId'),
            创建=属性['createWorkspace'],
            选中=属性['onPick'],
            关闭=属性['onClose'],
            忙报告=属性.get('onBusyChange'),
            渲染流=属性['renderDirectoryFlow'],
        )


class 工作区挑选流(组件):
    '菜单列加目录流。目录交互本身由目录流洞里的占用者负责'
    __样式表__=所有样式
    __监听事件__=(工作区列表变了,槽位变了)
    必需份额=('工作区','槽位','目录流洞','createWorkspace','renderDirectoryFlow','onPick','onClose')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '流开与挑选中留在实例上。忙的初值与工作区快捷控制里目录忙的初值一致'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.流开=False
        自身.正在挑选=False
        自身.上次忙=False

    def 流可用(自身)->bool:
        '目录流洞有没有被填上'
        return len(自身.属性['槽位'].entries(自身.属性['目录流洞']))>0

    def 菜单条目(自身,规格:挑选流规格,忙:bool)->tuple:
        '菜单条目与添加项。只添加模式下菜单只有添加这一项'
        工作区列=自身.属性['工作区'].读列表().条目
        添加项=[{
            'id':添加令牌,'label':'添加工作区…','disabled':忙,
            'icon':图标('plus-16',{'size':16}),
        }] if 自身.流可用() else []
        if 规格.只添加 or len(工作区列)==0:
            return 添加项,添加项
        条目=[]
        for 工作区 in 工作区列:
            条目.append({
                'id':工作区.标识,
                'label':浏览树工具.工作区显示标题(工作区.标题,默认工作区名),
                'disabled':忙,
                'icon':图标('folder-close-16',{'size':16}),
            })
        return 条目,添加项

    def 子组件(自身):
        '菜单列。目录流节点由洞里的占用者直接交出，不占坑'
        规格=挑选流规格工具.读挑选流规格(自身.属性)
        忙=自身.流开 or 自身.正在挑选
        自身.上报忙(规格,忙)
        条目,添加项=自身.菜单条目(规格,忙)
        快照=自身.属性['工作区'].读列表()
        只有添加=(len(条目)==0 and len(添加项)==1)
        开=规格.打开 and not 只有添加 and len(条目)>0
        if 规格.打开 and 只有添加 and not 忙 and 快照.阶段=='ready':
            自身.流开=True
        if 开 is not True:
            return
        yield ('菜单',菜单,{
            'open':True,
            'items':条目,
            'footer':添加项,
            'selectedId':规格.选定,
            'onSelect':自身.选中,
            'onClose':规格.关闭,
            'side':'bottom',
            'align':'end',
        })

    def 上报忙(自身,规格:挑选流规格,忙:bool):
        '目录忙只在这一处上报，同一状态不重复报'
        if 忙==自身.上次忙:
            return
        自身.上次忙=忙
        if 规格.忙报告 is not None:
            规格.忙报告(忙)

    def 渲染(自身)->元素:
        '菜单列与目录流节点并排，两者各自定位'
        规格=挑选流规格工具.读挑选流规格(自身.属性)
        if 自身.流开 and not 自身.流可用():
            自身.流开=False
        子=[]
        菜单坑=自身.取坑('菜单')
        if 菜单坑 is not None:
            子.append(菜单坑)
        子.extend(页面节点工具.收集槽产出(规格.渲染流({
            'open':自身.流开,
            'busy':自身.正在挑选,
            'onPicked':自身.选了,
            'onCancel':自身.取消流,
            'onError':自身.流出错,
        })))
        return span({'style':'display:contents'},*子)

    def 采纳目录(自身,规格:挑选流规格,路径:str):
        '采纳成功就选中并收起。失败原样抛出，渲染器会把它画成这一格的故障面'
        try:
            工作区=规格.创建({'path':路径})
        finally:
            自身.正在挑选=False
        自身.流开=False
        规格.选中(工作区.标识)
        自身.刷新()

    def 打开目录流(自身,规格:挑选流规格):
        '关掉菜单，打开目录流'
        规格.关闭()
        自身.流开=True

    def 选中(自身,标识:object):
        '添加则开流，否则选这个工作区'
        if 标识==添加令牌:
            自身.打开目录流(挑选流规格工具.读挑选流规格(自身.属性))
            自身.刷新()
            return
        挑选流规格工具.读挑选流规格(自身.属性).选中(标识)

    def 选了(自身,路径:str):
        '采纳期间流保持忙'
        自身.正在挑选=True
        自身.采纳目录(挑选流规格工具.读挑选流规格(自身.属性),路径)

    def 取消流(自身):
        '关掉流'
        if 自身.流开 is not True:
            return
        自身.流开=False
        自身.刷新()

    def 流出错(自身,_消息:object):
        '目录交互自己失败。错误对话框随浮层旧形态一起删掉了，这里只收起流'
        自身.流开=False
        自身.刷新()


class 工作区选择器(组件):
    '对话空态。挑选流只在这里起一份，状态都在那一份里'
    __样式表__=所有样式
    __监听事件__=(工作区列表变了,槽位变了)
    必需份额=('工作区','槽位','目录流洞','createWorkspace','renderSlot','onPick','onClose')

    def 子组件(自身):
        '对话空态上的挑选流'
        属性=自身.属性

        def 画英雄流(流主:object)->object:
            '英雄上的目录流洞'
            return 属性['renderSlot']('conversation.hero.workspace.directoryFlow',流主)

        yield ('挑选流',工作区挑选流,{
            'open':属性.get('open'),
            '工作区':属性['工作区'],
            '槽位':属性['槽位'],
            '目录流洞':属性['目录流洞'],
            'createWorkspace':属性['createWorkspace'],
            'renderDirectoryFlow':画英雄流,
            'selectedId':属性.get('selectedId'),
            'onPick':属性['onPick'],
            'onClose':属性['onClose'],
        })

    def 渲染(自身)->元素:
        '挑选流自己是一棵不占布局的包裹，这里原样放它的坑'
        子=[]
        坑=自身.取坑('挑选流')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)
