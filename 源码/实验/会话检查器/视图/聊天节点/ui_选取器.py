'在主对话上盖一层接住点击的罩，鼠标移过预览命中，点一下选定'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from .....客户端.样式工具 import 页面样式工具
lazy from ...样式_检查器 import 样式模块
lazy from .高亮 import 聊天高亮工具
lazy from .文档对象 import 聊天文档工具
lazy from .选取匹配 import 聊天匹配工具

__all__=['聊天选取器']

指针事件=('pointerdown','pointerup','mousedown','mouseup','auxclick','dblclick','contextmenu')
#罩要拦的是这些指针动作：不拦就落到下面的对话上，滚轮与点击另走自己的路
按行=1#WheelEvent.DOM_DELTA_LINE
按页=2#WheelEvent.DOM_DELTA_PAGE


class 尺寸值工具:
    '从样式文本读尺寸数字'
    @staticmethod
    def 读尺寸值(文本:object)->float|None:
        '从样式值开头读一个数。读不出来交回 None'
        数字=''
        for 字 in str(文本).strip():
            if 字.isdigit() or 字=='.':
                数字=数字+字
                continue
            break
        if 数字=='' or 数字=='.':
            return None
        return float(数字)


class 聊天选取器:
    '''一次选取手势的全部现场：罩、预览框、监听与两个观察器

    罩挂在 body 上，矩形对齐主对话的可见区域，所以点在它身上就等于点在对话上。
    命中不从事件目标读，而是按指针坐标向下列元素再跳过罩与预览框，
    这样预览跟着指针走，罩本身却永远不算被选中。'''

    def __init__(自身,获取对话根:可调用,所属按钮:object,选定回调:可调用,取消回调:可调用,释放回调:可调用,锚表:object):
        '''获取对话根 交回当前会话的主对话列，这一页没有时是 None。
        所属按钮 是发起选取的那枚按钮：它被藏起或摘掉，这次选取就作废。
        选定回调 收匹配到的目标，交回 True 表示选完了，False 表示留着罩继续选。
        取消回调 清掉发起方的选取状态。释放回调 在 DOM 资源撤掉之后忘掉这次手势。
        锚表 是这一页的聊天行锚表：节点与回合的身份在行记录上，DOM 只留空标记'''
        自身.获取对话根=获取对话根
        自身.所属按钮=所属按钮
        自身.选定回调=选定回调
        自身.取消回调=取消回调
        自身.释放回调=释放回调
        自身.锚表=锚表
        自身.点击罩=None#接住点击的那一层
        自身.预览矩形=None#指针下那一块的高亮框
        自身.页面根=None#罩对齐的那个对话列
        自身.观察=None#MutationObserver
        自身.缩放=None#ResizeObserver
        自身.已拆=False#资源已经撤掉，释放回调只走一次
        #监听要摘，摘的时候必须交回同一个可调用对象。绑定方法每次取名都是新对象，
        #桥上会当成另一个回调登记，所以这里各存一份
        自身.移动句柄=自身.移动
        自身.隐藏句柄=自身.隐藏
        自身.点击句柄=自身.点击
        自身.滚轮句柄=自身.滚轮
        自身.压下句柄=自身.压下
        自身.按键句柄=自身.按键
        自身.取消句柄=自身.取消
        自身.定位句柄=自身.定位
        自身.核对句柄=自身.核对

    def 开始(自身)->bool:
        '在可见的主对话上装罩。一个实例只管一次手势，没有可见的对话或按钮时交回 False'
        if 自身.已拆:
            return False#释放过的实例不再持有任何 DOM，再起手没人能收它
        对话列=自身.获取对话根()
        if 对话列 == None or not 聊天文档工具.已显示(对话列) or not 聊天文档工具.已显示(自身.所属按钮):
            return False
        文档=对话列.ownerDocument
        窗口=文档.defaultView
        罩=文档.创建元素(div({
            'class':'chatPickMask',
            'data-dsh-css':样式模块,
            'data-session-inspector-picker':'',
            'aria-hidden':'true',
        }))
        if not 聊天高亮工具.放置聊天高亮(罩,对话列):
            return False
        自身.页面根=对话列
        #监听先挂好再把罩送进页面，免得头几个指针事件落空
        罩.addEventListener('pointermove',自身.移动句柄)
        罩.addEventListener('pointerleave',自身.隐藏句柄)
        罩.addEventListener('click',自身.点击句柄)
        罩.addEventListener('wheel',自身.滚轮句柄,{'passive':False})
        for 名 in 指针事件:
            罩.addEventListener(名,自身.压下句柄)
        自身.点击罩=文档.body.追加子节点(罩)
        窗口.addEventListener('keydown',自身.按键句柄,True)
        窗口.addEventListener('blur',自身.取消句柄)
        窗口.addEventListener('scroll',自身.定位句柄,True)
        窗口.addEventListener('resize',自身.定位句柄)
        #属性变化也要看住：藏起来、收起或换掉的祖先会让罩的矩形失真
        观察=页面样式工具.开结构观察(窗口,自身.核对句柄)
        自身.观察=观察
        if 观察 != None:
            看项={'attributes':True,'attributeFilter':['hidden','style','class'],'childList':True}
            for 起始 in (自身.所属按钮,对话列):
                当前=起始
                while 当前 != None:
                    观察.observe(当前,看项)
                    当前=当前.parentElement
        #尺寸观察直接量对话列：窗口尺寸没变的布局重排也会改它的矩形
        缩放=页面样式工具.开尺寸观察(窗口,自身.定位句柄)
        if 缩放 != None:
            缩放.observe(对话列)
        自身.缩放=缩放
        return True

    def 释放(自身):
        '撤掉罩、监听与两个观察器。选定与取消回调都不调'
        if 自身.已拆:
            return
        自身.已拆=True
        罩=自身.点击罩
        根=自身.页面根
        文档=None if 根 == None else 根.ownerDocument
        if 罩 != None:
            罩.removeEventListener('pointermove',自身.移动句柄)
            罩.removeEventListener('pointerleave',自身.隐藏句柄)
            罩.removeEventListener('click',自身.点击句柄)
            罩.removeEventListener('wheel',自身.滚轮句柄)
            for 名 in 指针事件:
                罩.removeEventListener(名,自身.压下句柄)
            罩.remove()
        自身.点击罩=None
        自身.页面根=None
        if 文档 != None:
            窗口=文档.defaultView
            窗口.removeEventListener('keydown',自身.按键句柄,True)
            窗口.removeEventListener('blur',自身.取消句柄)
            窗口.removeEventListener('scroll',自身.定位句柄,True)
            窗口.removeEventListener('resize',自身.定位句柄)
        观察=自身.观察
        自身.观察=None
        if 观察 != None:
            观察.disconnect()
        缩放=自身.缩放
        自身.缩放=None
        if 缩放 != None:
            缩放.disconnect()
        自身.隐藏()
        自身.释放回调()

    def 当前根(自身)->object:
        '这次手势对齐的那一列。换了会话、藏起来或按钮不见了就没有'
        根=自身.页面根
        if 根 == None:
            return None
        if 自身.获取对话根() is not 根 or not 聊天文档工具.已显示(根) or not 聊天文档工具.已显示(自身.所属按钮):
            return None
        return 根

    def 定位(自身,事件:object=None,观察者:object=None):
        '滚动、窗口尺寸或对话盒子变了：先收起预览，再按新矩形重装罩'
        自身.隐藏()
        自身.核对()

    def 核对(自身,记录:object=None,观察者:object=None):
        '罩还在，并且仍然对齐一个可见的对话；否则取消这次选取'
        if 自身.点击罩 == None:
            return
        根=自身.当前根()
        if 根 == None or not 聊天高亮工具.放置聊天高亮(自身.点击罩,根):
            自身.取消()

    def 命中(自身,事件:object)->dict|None:
        '指针下最靠上的一个对话元素与它所在的列'
        if 自身.点击罩 == None:
            return None
        根=自身.当前根()
        if 根 == None:
            自身.取消()
            return None
        for 元素 in 根.ownerDocument.elementsFromPoint(事件.clientX,事件.clientY):
            if 元素 is 自身.点击罩 or 元素 is 自身.预览矩形:
                continue
            if 聊天文档工具.在聊天内(元素,根):
                return {'element':元素,'root':根}
            return None
        return None

    def 隐藏(自身,事件:object=None):
        '收起预览框'
        框=自身.预览矩形
        if 框 == None:
            return
        自身.预览矩形=None
        框.remove()

    def 取消(自身,事件:object=None):
        '停掉这次手势，并清掉发起方的选取状态'
        if 自身.点击罩 == None:
            return
        自身.释放()
        自身.取消回调()

    def 移动(自身,事件:object):
        '指针移过时预览指针下那一块的身份'
        命中=自身.命中(事件)
        匹配=None if 命中 == None else 聊天匹配工具.匹配聊天元素(命中['element'],命中['root'],自身.锚表)
        if 匹配 == None:
            自身.隐藏()
            return
        文档=匹配['element'].ownerDocument
        框=自身.预览矩形
        if 框 == None:
            框=文档.创建元素(div({
                'class':'chatPick',
                'data-dsh-css':样式模块,
                'data-session-inspector-highlight':'pick',
                'aria-hidden':'true',
            }))
        if not 聊天高亮工具.放置聊天高亮(框,匹配['element']):
            自身.隐藏()
            return
        if 自身.预览矩形 == None:
            自身.预览矩形=文档.body.追加子节点(框)

    def 压下(自身,事件:object):
        '指针动作不再落到下面的对话上'
        事件.preventDefault()
        事件.stopImmediatePropagation()

    def 点击(自身,事件:object):
        '左键点一下选定。选定回调交回 False 就留着罩再选'
        自身.压下(事件)
        if 事件.button != 0:
            return
        命中=自身.命中(事件)
        匹配=None if 命中 == None else 聊天匹配工具.匹配聊天元素(命中['element'],命中['root'],自身.锚表)
        if 匹配 != None and 自身.选定回调(匹配['target']):
            自身.释放()

    def 滚轮(自身,事件:object):
        '把滚轮转给指针下的对话滚动口。罩接住了这一滚，就只能自己转'
        自身.压下(事件)
        命中=自身.命中(事件)
        当前=None if 命中 == None else 命中['element']
        while 当前 != None:
            if 当前.matches('[data-conversation-scroll], [data-step-process-body]'):
                向下=(
                    事件.deltaY<0 and 当前.scrollTop>0
                    or 事件.deltaY>0 and 当前.scrollTop+当前.clientHeight<当前.scrollHeight
                )
                向右=(
                    事件.deltaX<0 and 当前.scrollLeft>0
                    or 事件.deltaX>0 and 当前.scrollLeft+当前.clientWidth<当前.scrollWidth
                )
                #这一层在这个方向上滚到头了，就换上一层再试
                if 事件.deltaY!=0 and 向下 or 事件.deltaX!=0 and 向右:
                    窗口=当前.ownerDocument.defaultView
                    比例=1.0
                    if 事件.deltaMode==按页:
                        比例=float(当前.clientHeight)
                    elif 事件.deltaMode==按行:
                        #行高有时是 normal，退回字号；两者都读不出来才是 1 倍，与上游同一个兜底
                        样式=窗口.getComputedStyle(当前)
                        比例=尺寸值工具.读尺寸值(样式.lineHeight)
                        if 比例 == None:
                            比例=尺寸值工具.读尺寸值(样式.fontSize)
                        if 比例 == None:
                            比例=1.0
                    当前.scrollBy({'top':事件.deltaY*比例,'left':事件.deltaX*比例,'behavior':'instant'})
                    return
            当前=当前.parentElement

    def 按键(自身,事件:object):
        'Escape 取消这次选取'
        if 事件.key!='Escape':
            return
        自身.压下(事件)
        自身.取消()
