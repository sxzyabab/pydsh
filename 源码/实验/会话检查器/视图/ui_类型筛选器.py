'锚定的类型筛选。候选同步算完，Enter、确认或点候选才生效'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input as 输入元素,span
lazy from ....客户端.ui_基础界面组件 import 描边图标工具
lazy from ....客户端.ui_基础界面组件 import 摆位规格,锚名工具
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_检查器 import 样式模块,所有样式

__all__=['类型筛选器']

序号=0
面板摆位=摆位规格(锚点侧='bottom',对齐='start',间隙=4,边距=12)


class 候选行(button):
    '面板里的一条候选。点它等于确认这个类型'
    def __init__(自身,编号:str,类型:str,选中:bool,确认:可调用):
        '记下这条候选的类型与确认回调'
        自身.类型=类型
        自身.确认=确认
        属性={
            'id':编号,
            'type':'button',
            'role':'option',
            'aria-selected':'true' if 选中 else 'false',
            'tabindex':'-1',
            'title':类型,
            '指针按下时':自身.按下,
            '被点击时':自身.点击_筛选按钮,
        }
        super().__init__(属性,类型)

    def 按下(自身,事件:object):
        '按下时别让输入框失焦'
        事件.preventDefault()

    def 点击_筛选按钮(自身,事件:object):
        '用这个类型确认'
        自身.确认(自身.类型)


class 筛选动作钮(button):
    '筛选面板底部的一枚动作按钮'
    def __init__(自身,文本:str,按下:可调用):
        '动作由调用方给'
        super().__init__({'type':'button','被点击时':按下},文本)


class 类型筛选器(组件):
    '编辑类型片段。没确认之前不筛选表格'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地状态。按钮与面板都由描述建'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False#面板是否打开
        自身.草稿=''#正在输入
        自身.活动=-1#键盘选中的候选
        自身.结果=None#最近一次候选
        自身.需选中=False#打开时把草稿全选
        global 序号
        序号=序号+1
        自身.编号='session-inspector-filter-'+str(序号)
        自身.锚名=锚名工具.新锚名('筛选触发')#锚名一次算定，按钮与面板必须写同一个字符串

    def 渲染(自身)->object:
        '按钮常驻，漏斗图标是描述。打开时面板整份一起交出去'
        已确认=自身.属性.get('value') or ''
        提示='筛选类型' if 已确认=='' else '筛选类型: *'+已确认+'*'
        钮属性={
            'type':'button',
            'class':'typeFilterButton',
            'data-dsh-css':样式模块,
            'aria-label':'筛选类型',
            'aria-haspopup':'dialog',
            'aria-expanded':'true' if 自身.打开 else 'false',
            'aria-pressed':'true' if 已确认!='' else 'false',
            'title':提示,
            '被点击时':自身.点击_筛选按钮,
        }
        钮属性['锚点名称']=自身.锚名
        子=[button(钮属性,描边图标工具.描边图标({'size':13},'0 0 16 16',[
            'M2 3h12L9.5 8v5l-3-1.5V8L2 3Z',
        ],13,1.3))]
        if 自身.打开:
            子.append(自身.面板描述())
        return span({'class':'typeFilterAnchor','data-dsh-css':样式模块},*子)

    def 面板描述(自身)->object:
        '输入、说明、候选、状态和按钮行一次写完'
        #候选要对上这份草稿，键盘高亮才写回输入框
        当前=自身.结果 if 自身.结果 is not None and 自身.结果.get('query')==自身.草稿 else None
        候选项=() if 当前 is None else tuple(当前.get('items') or ())
        选中=自身.活动 if 0<=自身.活动<len(候选项) else -1
        输入属性={
            'class':'typeFilterInput',
            'data-dsh-css':样式模块,
            'data-filter-input':'',
            'value':自身.草稿,
            'role':'combobox',
            'aria-label':'类型关键词',
            'aria-autocomplete':'list',
            'aria-expanded':'true',
            'aria-controls':自身.编号+'-types',
            'placeholder':'输入类型片段，如 delta',
            '输入中时':自身.输入变了,
            '键按下时':自身.输入键,
        }
        if 自身.需选中:
            输入属性['autoFocus']=True
        if 选中>=0:
            输入属性['aria-activedescendant']=自身.编号+'-option-'+str(选中)
        列表属性={
            'id':自身.编号+'-types',
            'class':'typeFilterOptions',
            'data-dsh-css':样式模块,
            'role':'listbox',
            'aria-label':'类型候选',
            'aria-busy':'true' if 当前 is None else 'false',
        }
        #说明、状态和确认按钮跟候选一次放进面板
        列表子=[]
        for 下标,类型 in enumerate(候选项):
            列表子.append(候选行(
                自身.编号+'-option-'+str(下标),类型,选中==下标,自身.确认))
        内容子=[
            输入元素(输入属性),
            div({'class':'typeFilterHelp','data-dsh-css':样式模块},
                '默认包含匹配（*关键词*）；Enter 确认，Esc 取消。'),
            div(列表属性,*列表子),
        ]
        if 当前 is None:
            内容子.append(div({'role':'status'},'正在查找候选…'))
        elif 当前.get('error') is not None:
            内容子.append(div({'role':'alert'},'无法获取类型候选。 '+str(当前['error'])))
        elif len(候选项)==0:
            内容子.append(div({'role':'status'},'没有匹配候选，仍可确认当前关键词。'))
        内容子.append(div({'class':'typeFilterActions','data-dsh-css':样式模块},
            筛选动作钮('清空',自身.清空),
            筛选动作钮('取消',自身.取消),
            筛选动作钮('确认筛选',自身.应用),
        ))
        面板属性={
            'class':'typeFilterPanel',
            'data-dsh-css':样式模块,
            'data-filter-panel':'',
            'role':'dialog',
            'aria-label':'筛选类型',
            '被点击时':自身.面板点击,
        }
        return div(面板属性,div({},*内容子),样式=面板摆位.定位样式(自身.锚名))

    def 面板点击(自身,事件:object):
        '面板里的点不再冒到按钮上，否则交互一次就把面板关掉'
        事件.stopPropagation()

    def 算候选(自身):
        '同步取候选。失败留在结果里，不让旧结果盖住新查询'
        try:
            候选列表=自身.属性['suggest'](自身.草稿)
            自身.结果={'query':自身.草稿,'items':list(候选列表)}
        except Exception as 错误:
            自身.结果={'query':自身.草稿,'items':[],'error':str(错误)}
        自身.活动=-1

    def 点击_筛选按钮(自身,事件:object):
        '再点一次就合上，否则用已确认的查询打开'
        if 自身.打开:
            自身.关闭()
            return
        自身.草稿=自身.属性.get('value') or ''
        自身.结果=None
        自身.活动=-1
        自身.需选中=True
        自身.打开=True
        自身.算候选()
        自身.刷新()

    def 关闭(自身):
        '合上面板'
        if 自身.打开 is False:
            return
        自身.打开=False
        自身.活动=-1
        自身.需选中=False
        自身.刷新()

    def 确认(自身,查询:str):
        '交给表格并合上'
        自身.属性['apply'](查询)
        自身.关闭()

    def 输入变了(自身,事件:object):
        '改草稿并清掉键盘选中'
        自身.草稿=事件.currentTarget.value
        自身.活动=-1
        自身.算候选()
        自身.刷新()

    def 输入键(自身,事件:object):
        '上下移动候选，Enter 确认。输入法确认不拦截'
        if getattr(事件,'isComposing',False) or getattr(事件,'keyCode',0)==229:
            return
        现在=自身.结果.get('items') if 自身.结果 is not None and 自身.结果.get('query')==自身.草稿 else []
        当前选=自身.活动 if 0<=自身.活动<len(现在) else -1
        if 事件.key in ('ArrowDown','ArrowUp'):
            事件.preventDefault()
            if len(现在)==0:
                自身.活动=-1
            elif 当前选<0:
                自身.活动=0 if 事件.key=='ArrowDown' else len(现在)-1
            else:
                移动量=1 if 事件.key=='ArrowDown' else -1
                自身.活动=(当前选+移动量+len(现在))%len(现在)
            自身.刷新()
        elif 事件.key=='Enter':
            事件.preventDefault()
            用词=自身.草稿
            if 0<=当前选<len(现在):
                用词=现在[当前选]
            自身.确认(用词)
        elif 事件.key=='Escape':
            事件.preventDefault()
            事件.stopPropagation()
            自身.关闭()

    def 清空(自身,事件:object):
        '清草稿并回到输入框'
        自身.草稿=''
        自身.活动=-1
        自身.需选中=True
        自身.算候选()
        自身.刷新()

    def 取消(自身,事件:object):
        '不改已确认的查询'
        自身.关闭()

    def 应用(自身,事件:object):
        '用当前草稿确认'
        自身.确认(自身.草稿)
