'一轮改动的审阅页：选一个文件，看单栏或左右对比'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import (
    描边图标工具,描边图标集,具名图标,
)
lazy from ..ui_基础界面组件 import 摆位规格,锚名工具
lazy from ..ui_基础界面组件 import 路径显示
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .改动 import 已改文件网址
lazy from .产出文件 import 产出状态,产出文件
lazy from .文件动作 import 槽名审阅文件动作
lazy from .审阅存储 import 变化事件,审阅变化事件
lazy from ..ui_侧边栏_右侧 import 页签变了
lazy from .样式_审阅标签 import 样式模块,所有样式 as 审阅标签样式表
lazy from .样式_产出文件 import 所有样式 as 对比样式表
lazy from .审阅标签读取 import 审阅标签读取,审阅视图,计算审阅计数,分组

__all__=['审阅标签','样式模块','所有样式']

所有样式=(*审阅标签样式表,*对比样式表)

对比样式='FileDiff'
会话列表变了='session/list-changed'#会话列表源换值后广播


class 审阅标签(审阅标签读取, 组件):
    '文件选择器后面的对比，或还在读、已经没有的占位'
    __样式表__=审阅标签样式表
    必需份额=('页签','存储','对比','打开器','摘要','会话面')
    __监听事件__=(页签变了,变化事件,审阅变化事件,会话列表变了)

    def __init__(自身,属性:dict):
        '菜单开合留在实例上，锚名一次算定'
        super().__init__(属性)
        自身.视图=None
        自身.菜单开=False
        自身.选择锚名=锚名工具.新锚名('审阅选择')#锚名一次算定，选择钮与菜单写同一个字符串

    def 渲染(自身)->object:
        '抬头工具与对比正文'
        自身.视图=自身.读视图()
        视图=自身.视图
        头子=[]
        if 视图.文件 is None:
            头子.append(span({
                'data-dsh-css':样式模块,
                'class':'selectorLabel',
            },'第 '+str(视图.坐标.回合号)+' 轮改动'))
        else:
            头子.append(自身.计算选择钮(视图))
            头子.append(span({
                'data-dsh-css':样式模块,
                'class':'counts',
            },*计算审阅计数(视图.文件)))
        工具子=[自身.计算左右钮(视图),自身.计算换行钮(视图)]
        if 视图.文件 is not None:
            工具子.append(自身.计算打开钮(视图))
            槽节点=自身.计算动作槽(视图)
            if 槽节点 is not None:
                工具子.append(槽节点)
        头子.append(span({
            'data-dsh-css':样式模块,
            'class':'tools',
        },*工具子))
        头=div({'data-dsh-css':对比样式,'class':'header'},*头子)
        内子=[头]
        if 视图.摘要态=='loading':
            内子.append(产出状态('正在读取改动…',角色='status'))
        elif 视图.摘要态=='missing':
            内子.append(产出状态('这轮改动的内容已不可用'))
        if 视图.文件 is not None:
            内子.append(产出文件({
                'state':视图.对比态,
                'split':视图.左右,
                'wrap':视图.换行,
                'retry':自身.重试,
            }))
        菜单=自身.计算文件菜单(视图)
        if 菜单 is not None:
            内子.append(菜单)
        return div({
            'data-dsh-css':对比样式,
            'class':'root',
            'data-changes-review':'',
            'data-review-state':视图.摘要态,
        },*内子,样式={'height':'100%'})

    ################################ 抬头 ################################

    def 计算选择钮(自身,视图:审阅视图)->object:
        '选择按钮。展开状态写在属性上，锚名写在自己的样式上'
        return 选择按钮(
            视图.文件.展示名,视图.文件.路径,自身.菜单开,自身.点击_选择按钮,自身.选择锚名)
    def 计算文件菜单(自身,视图:审阅视图)->object|None:
        '文件菜单。条目来自完整文件表，贴在选择钮下面'
        if 自身.菜单开 is not True or 视图.文件 is None:
            return None
        行=[]
        下标=0
        for 文件 in 视图.文件表:
            if 文件.二进制 is True:
                计数文='二进制'
            elif 文件.过大 is True:
                计数文='过大'
            else:
                计数文='+'+str(分组(文件.增加))+' -'+str(分组(文件.删除))
            行.append(button({
                'type':'button',
                'role':'menuitem',
                'class':'item',
                'data-dsh-css':样式模块,
                'aria-current':'true' if 下标==视图.下标 else None,
                '被点击时':自身.选中(下标),
            },span({'data-dsh-css':样式模块,'class':'itemPath'},文件.展示名),
                span({'data-dsh-css':样式模块,'class':'itemCounts'},计数文)))
            下标+=1
        return div({
            'class':'selector 菜单列',
            'data-dsh-css':样式模块,
            'role':'menu',
        },*行,样式=摆位规格(
            锚点侧='bottom',对齐='start',间隙=4,边距=12).定位样式(自身.选择锚名))

    def 计算左右钮(自身,视图:审阅视图)->object:
        '左右与单栏的开关'
        标签='切换为单栏对比' if 视图.左右 else '切换为左右对比'
        图=描边图标工具.描边图标({'class':'compareIcon'},'0 0 16 16',[
            'M6 1.5H2.5C1.94772 1.5 1.5 1.94772 1.5 2.5V13.5C1.5 14.0523 1.94772 14.5 2.5 14.5H6C6.55228 14.5 7 14.0523 7 13.5V2.5C7 1.94772 6.55228 1.5 6 1.5Z',
            'M13.5 1.5H10C9.44772 1.5 9 1.94772 9 2.5V13.5C9 14.0523 9.44772 14.5 10 14.5H13.5C14.0523 14.5 14.5 14.0523 14.5 13.5V2.5C14.5 1.94772 14.0523 1.5 13.5 1.5Z',
        ],16,1)
        return button({
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-pressed':'true' if 视图.左右 else 'false',
            'aria-label':'左右对比',
            'title':标签,
            'data-review-tool':'split',
            '被点击时':自身.点击_左右按钮,
        },图)

    def 计算换行钮(自身,视图:审阅视图)->object:
        '换行开关，图标表示点下去会变成什么'
        if 视图.换行 is True:
            图=描边图标集.不换行填充({})
            标签='关闭自动换行'
        else:
            图=描边图标集.换行填充({})
            标签='开启自动换行'
        return button({
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-pressed':'true' if 视图.换行 else 'false',
            'aria-label':'自动换行',
            'title':标签,
            'data-review-tool':'wrap',
            '被点击时':自身.点击_换行按钮,
        },图)

    def 计算打开钮(自身,视图:审阅视图)->object:
        '在侧边栏打开整个文件'
        标签='在侧边栏打开 '+视图.文件.展示名
        return button({
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-label':标签,
            'title':'在侧边栏打开整个文件',
            'data-review-tool':'open-file',
            '被点击时':自身.点击_打开按钮,
        },具名图标.检视12({}))

    def 计算动作槽(自身,视图:审阅视图)->object|None:
        '这个已改文件的原生动作槽'
        槽=自身.取回调('renderSlot')
        if callable(槽) is not True:
            return None
        return 槽(槽名审阅文件动作,{
            'actionUrl':已改文件网址(视图.会话标识,视图.坐标.序号,视图.下标),
            'available':视图.可原生,
            'pending':视图.阶段=='opening' or 视图.阶段=='revealing',
            'onAction':自身.搭动作(),
        })

    def 搭动作(自身)->可调用:
        '打开或揭示这个已改文件'
        def 动作(动作名:object,应用:object=None)->object:
            '交给打开控制器'
            视图=自身.视图
            打开=自身.取回调('openChanged')
            if callable(打开):
                return 打开(视图.会话标识,视图.坐标.序号,
                    视图.下标,动作名,应用)
            return None
        return 动作

    ################################ 交互 ################################

    def 点击_选择按钮(自身,事件:object=None):
        '打开或关掉文件菜单'
        自身.菜单开=自身.菜单开 is not True
        自身.刷新()

    def 选中(自身,下标:int)->可调用:
        '换成菜单里的文件'
        def 点击_文件项(事件:object=None):
            '选中这一份'
            视图=自身.视图
            自身.属性['存储'].已选(视图.签标识,下标)
            自身.菜单开=False
            自身.刷新()
        return 点击_文件项

    def 点击_左右按钮(自身,事件:object=None):
        '左右和单栏对调'
        视图=自身.视图
        自身.属性['存储'].切换左右(视图.签标识)

    def 点击_换行按钮(自身,事件:object=None):
        '换行开关'
        视图=自身.视图
        自身.属性['存储'].切换换行(视图.签标识)

    def 点击_打开按钮(自身,事件:object=None):
        '在侧边栏打开整个文件'
        视图=自身.视图
        动作=视图.页签记录['actions'] if 'actions' in 视图.页签记录 else None
        if type(动作) is not dict:
            return
        if 'openResource' not in 动作:
            return
        打开=动作['openResource']
        if callable(打开):
            打开(工作区路径工具.文件地址为(视图.会话标识,视图.目录,视图.文件.路径))

    def 重试(自身):
        '再读这一份对比'
        视图=自身.视图
        if 视图 is None or 视图.文件 is None:
            return
        读=自身.取回调('loadChangesDiff')
        if callable(读):
            读(视图.会话标识,视图.坐标.序号,视图.下标)


class 选择按钮(button):
    '选择要查看的文件。展开状态与锚名写在属性与样式上'

    def __init__(自身,展示名:str,路径:str,菜单开:bool,点击:object,锚名:str):
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'selectorButton',
            'type':'button',
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 菜单开 else 'false',
            'aria-label':'选择要查看的文件',
            'title':展示名,
            'data-review-file':路径,
            '被点击时':点击,
        },路径显示(展示名),描边图标集.下箭头({'size':12}),
            样式={'anchor-name':锚名})
