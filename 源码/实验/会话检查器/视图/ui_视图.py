'侧栏里的一份检查器。展示形式只在这里切换，不另注册对话视图'
from __future__ import annotations
lazy from pywebbridge.元素 import button,option,select,span
lazy from ....客户端.ui_基础界面组件 import circle,path,svg
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_检查器 import 样式模块,所有样式
lazy from .ui_检查器表格 import 检查器表格

__all__=['会话检查器视图']


class 会话检查器视图(组件):
    '一张表，工具栏里切换原始数据和对话分组'
    __样式表__=所有样式
    需要页面能力=True
    必需份额=(
        '对话模型','日志模型','会话','loadOlder','recordType',
        '对象引用','对象行','logChatTarget',
    )

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存模式与点选结果，节点全由描述建'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.模式='session-log'#当前展示
        自身.选取中=False#正在点选
        自身.选取失败=False#点不上或没有对话
        自身.已选取行=None#点到的行

    def 渲染(自身)->object:
        '外壳不占布局，只交出当前模式那一张表的坑'
        坑=自身.取坑('表格')
        return span({'style':'display:contents','class':'inspectorRoot'},坑)

    def 子组件(自身)->tuple:
        '表格按模式换实例，标识带上模式，换展示就换一份'
        属性=自身.属性
        是对话=自身.模式=='chat-node'
        表属性={
            'title':'对话分组' if 是对话 else '原始数据',
            'modeSelector':自身.模式控件描述(),
            'pickedRow':自身.已选取行,
            'notice':自身.说明(),
            '模型':属性['对话模型'] if 是对话 else 属性['日志模型'],
            '会话':属性['会话'],
            'loadOlder':属性['loadOlder'],
            'typeOf':自身.类型于,
            'flash':是对话,
            'showTime':not 是对话,
            'navigation':{
                'target':自身.对话目标 if 是对话 else 属性['logChatTarget'],
            },
        }
        if 是对话:
            表属性['对象引用']=属性['对象引用']
            表属性['对象行']=属性['对象行']
        return (('表格',检查器表格,表属性),)

    def 模式控件描述(自身)->object:
        '展示形式下拉与点选按钮放在类型列标题里'
        #下拉在原始数据和对话分组之间换
        选择=select(
            {
                'class':'modeSelector',
                'data-dsh-css':样式模块,
                'aria-label':'展示形式',
                '已变更时':自身.改展示,
            },
            option({'value':'session-log','selected':自身.模式=='session-log'},'原始数据'),
            option({'value':'chat-node','selected':自身.模式=='chat-node'},'对话分组'),
        )
        准星=svg(
            {
                'width':'16','height':'16','viewBox':'0 0 16 16',
                'fill':'none','stroke':'currentColor','stroke-width':'1.3',
                'aria-hidden':'true',
            },
            circle({'cx':'8','cy':'8','r':'4.5'}),
            path({'d':'M8 0v5M8 11v5M0 8h5M11 8h5'}),
        )
        #点选进行中时，按钮标成已按下
        在选=自身.选取中
        选取按钮=button(
            {
                'class':'pickButton',
                'data-dsh-css':样式模块,
                'data-pick-toggle':'',
                'type':'button',
                'aria-label':'在对话面板中选取元素',
                'aria-pressed':'true' if 在选 else 'false',
                'title':'取消选取 (Esc)' if 在选 else '在对话面板中选取元素',
                '被点击时':自身.点击_选取,
            },
            准星,
        )
        return span({'class':'modeControls','data-dsh-css':样式模块},选择,选取按钮)

    def 说明(自身)->str|None:
        '选取中给出操作提示，没能开始则提示先打开对话'
        if 自身.选取中:
            return '当前表格没有匹配记录，请选择其他元素或按 Esc 取消。' if 自身.选取失败 else '在左侧 Chat 中悬停预览，点击选取；Esc 取消。'
        if 自身.选取失败:
            return '请先在主区域打开当前 Session 的 Chat。'
        return None

    def 类型于(自身,行键:str)->object:
        '当前行的原始类型'
        return 自身.属性['recordType'](行键,自身.模式)

    def 对话目标(自身,行键:str)->object:
        '对话行在对象表里的坐标'
        引用=自身.属性['对象行'](行键)
        if 引用 is None:
            return None
        return 引用.get('target')

    def 改展示(自身,事件:object):
        '换展示时取消选取和点选'
        自身.选取中=False
        自身.选取失败=False
        自身.已选取行=None
        所选值=事件.currentTarget.value
        自身.模式='chat-node' if 所选值=='chat-node' else 'session-log'
        自身.刷新()

    def 点击_选取(自身,事件:object):
        '再点一次就取消'
        自身.选取失败=False
        自身.选取中=not 自身.选取中
        自身.刷新()
