'共享模态键盘归属与焦点生命周期：栈顶层独占 Escape / Tab，关闭后把焦点还回打开前的控件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from weakref import WeakKeyDictionary as 弱键字典
lazy from pywebbridge import JavaScript对象
lazy from ...样式工具 import 页面会话
lazy from ..定位与交互.交互 import 合成观察,焦点轮廓

__all__=['模态选择器','模态层']

模态选择器='[role="dialog"][aria-modal="true"], [role="menu"]'
可聚焦=(
    'button:not(:disabled), input:not(:disabled), '
    'textarea:not(:disabled), select:not(:disabled), '
    'a[href], [tabindex="0"]'
)
层表=弱键字典()
能力表=弱键字典()


@数据类(frozen=True)
class 合成守卫:
    '观察合成交回来的两个函数。外部 dict 只在读的时候碰一次'
    挡住:object
    拆除:object


class 层记录:
    '栈里的一层。描述重建会换掉对话框节点，这一层的身份不变'
    def __init__(自身,对话框:JavaScript对象,关闭:可调用,还原焦点:JavaScript对象|None,合成:合成守卫):
        '关闭和还原焦点在入栈时定下，对话框节点可以之后换'
        自身.对话框=对话框
        自身.关闭=关闭
        自身.还原焦点=还原焦点
        自身.合成=合成


class 文档层:
    '一份文档上的层列。按键接上之后记在这里，栈空了再摘'
    def __init__(自身):
        '这一份文档还没有层'
        自身.层列=[]
        自身.已听=False
        自身.能力=None
        自身.按键=None


class 焦点工具:
    '对话框里可聚焦的控件，以及初始焦点与还原'
    @staticmethod
    def 初始焦点(对话框:JavaScript对象)->JavaScript对象:
        '先找显式 autofocus，再找第一个可聚焦控件，都没有就用对话框自身'
        初焦=对话框.查询元素('[data-modal-autofocus]')
        if 初焦 == None:
            初焦=对话框.查询元素(可聚焦)
        if 初焦 == None:
            初焦=对话框
        return 初焦

    @staticmethod
    def 可聚焦项(对话框:JavaScript对象)->list:
        '对话框里还能点到的控件。包在 inert 或 hidden 里的不算'
        项表=[]
        for 项 in 对话框.查询全部元素(可聚焦):
            if 项.closest('[inert], [hidden]') == None:
                项表.append(项)
        return 项表


class 模态层:
    '一页的模态栈：入栈、按键分发、关栈顶与焦点还原'
    @staticmethod
    def 读合成守卫(文档:JavaScript对象)->合成守卫:
        '把观察合成的 guards / dispose 收成对象'
        原始=合成观察.观察(文档)
        return 合成守卫(挡住=原始['guards'],拆除=原始['dispose'])

    @staticmethod
    def 取文档层(文档:JavaScript对象)->文档层:
        '这份文档还没有栈就建一份'
        if 文档 not in 层表:
            层表[文档]=文档层()
        return 层表[文档]

    @staticmethod
    def 确保能力(文档:JavaScript对象)->object|None:
        '按键要走页面能力。这份文档已经登记过就用那一份，否则按它所在窗口建一份，只用来听，不挂样式'
        if 文档 in 能力表:
            return 能力表[文档]
        窗口=文档.defaultView
        if 窗口 == None:
            return None
        能力=页面会话(窗口).能力
        能力表[文档]=能力
        return 能力

    @classmethod
    def 接上按键(类,文档:JavaScript对象,主:文档层):
        '这份文档还没有按键监听时接上。已经接过就不动'
        if 主.已听 is True:
            return
        能力=类.确保能力(文档)
        if 能力 == None:
            return

        def 按键(事件:JavaScript对象):
            '文档按键交给栈顶'
            类.分发按键(事件)

        能力.监听页面事件('keydown',按键)
        主.已听=True
        主.能力=能力
        主.按键=按键

    @staticmethod
    def 摘按键(主:文档层):
        '栈空了就把这份文档的按键摘掉'
        if 主.已听 is not True:
            return
        主.能力.摘页面事件('keydown',主.按键)
        主.已听=False
        主.按键=None

    @staticmethod
    def 摘掉一层(主:文档层,层:层记录):
        '按身份摘掉这一层。值相等不算同一层'
        序号=0
        while 序号<len(主.层列):
            if 主.层列[序号] is 层:
                del 主.层列[序号]
                return
            序号=序号+1

    @staticmethod
    def 事件文档(事件:JavaScript对象)->JavaScript对象|None:
        '按键目标是文档本身时它就在层表里，否则取它所属的文档'
        目标=事件.target
        if 目标 == None:
            return None
        if 目标 in 层表:
            return 目标
        return 目标.ownerDocument

    @staticmethod
    def 文档已在听(文档:JavaScript对象|None)->bool:
        '这份文档的栈已经接上按键。模态自己的监听看到真就让开'
        if 文档 == None or 文档 not in 层表:
            return False
        return 层表[文档].已听 is True

    @staticmethod
    def 对齐对话框(拆除器:可调用,新对话框:JavaScript对象):
        '描述重建换了对话框节点。焦点已经不在新节点里时再送一次'
        层=拆除器.层
        if 层.对话框 is 新对话框:
            return
        层.对话框=新对话框
        文档=新对话框.ownerDocument
        活跃=None
        if 文档 != None:
            活跃=文档.activeElement
        if 活跃 == None or 新对话框.contains(活跃) is not True:
            焦点轮廓.无轮廓聚焦(焦点工具.初始焦点(新对话框))

    @staticmethod
    def 关栈顶模态(文档:JavaScript对象):
        '前景对话框就是栈顶登记的那一个节点时，才用这一层的关闭回调'
        if 文档 not in 层表:
            return
        栈=层表[文档].层列
        if len(栈)==0:
            return
        顶=栈[-1]
        前景表=文档.查询全部元素(模态选择器)
        if len(前景表)==0:
            return
        前景=前景表[len(前景表)-1]
        if 前景 is 顶.对话框:
            顶.关闭()

    @staticmethod
    def 是否在模态后(锚点:JavaScript对象|None)->bool:
        '锚点不在栈顶那一层里面时为真。没有锚点或没有层时为假'
        if 锚点 == None:
            return False
        文档=锚点.ownerDocument
        if 文档 not in 层表:
            return False
        栈=层表[文档].层列
        if len(栈)==0:
            return False
        return 栈[-1].对话框.contains(锚点) is not True

    @staticmethod
    def 分发按键(事件:JavaScript对象):
        '只让栈顶处理 Escape 和 Tab。合成、修饰键和已经处理过的按键直接放过'
        if 事件.defaultPrevented is True:
            return
        目标=事件.target
        if 目标 == None:
            return
        文档=目标
        if 文档 not in 层表:
            文档=目标.ownerDocument
        if 文档 == None or 文档 not in 层表:
            return
        栈=层表[文档].层列
        if len(栈)==0:
            return
        顶=栈[-1]
        #合成输入和修饰键直接放过
        if 顶.合成.挡住(事件) is True:
            return
        if 事件.ctrlKey is True or 事件.altKey is True or 事件.metaKey is True:
            return
        键=事件.key
        #Escape 关栈顶，Tab 在首尾之间折返
        if 键=='Escape' and 事件.shiftKey is not True:
            事件.preventDefault()
            if 事件.repeat is not True:
                顶.关闭()
            return
        if 键!='Tab':
            return
        对话框=顶.对话框
        活跃=文档.activeElement
        if 活跃 != None and 活跃.closest('[role="menu"]') != None:
            return
        项表=焦点工具.可聚焦项(对话框)
        首=对话框
        尾=对话框
        if len(项表)>0:
            首=项表[0]
            尾=项表[-1]
        移键=事件.shiftKey is True
        在边=活跃 is 首 if 移键 else 活跃 is 尾
        在外=活跃 == None or 对话框.contains(活跃) is not True
        if 活跃 is 对话框 or 在外 or 在边:
            事件.preventDefault()
            目标焦点=尾 if 移键 else 首
            目标焦点.focus()

    @classmethod
    def 使用(类,对话框:JavaScript对象|None,打开:bool,关闭:可调用)->可调用:
        '打开则入栈、聚焦，并接上这份文档的按键。返回拆除器；未开或没有对话框时拆除器什么都不做'
        if not 打开 or 对话框 == None:
            def 空拆():
                '这一次没有层'
                return None
            return 空拆
        文档=对话框.ownerDocument
        主=类.取文档层(文档)
        能力=类.确保能力(文档)
        先前=None
        if 能力 != None:
            先前=能力.页面焦点元素()
        elif 文档 != None:
            先前=文档.activeElement
        层=层记录(对话框,关闭,先前,类.读合成守卫(文档))
        主.层列.append(层)
        类.接上按键(文档,主)
        活跃=None
        if 能力 != None:
            活跃=能力.页面焦点元素()
        elif 文档 != None:
            活跃=文档.activeElement
        if 活跃 == None or 对话框.contains(活跃) is not True:
            焦点轮廓.无轮廓聚焦(焦点工具.初始焦点(对话框))

        def 拆除():
            '出栈并摘掉合成。关掉的是栈顶才把焦点还回去'
            层.合成.拆除()
            是顶=len(主.层列)>0 and 主.层列[-1] is 层
            类.摘掉一层(主,层)
            if len(主.层列)==0:
                类.摘按键(主)
                if 文档 in 层表:
                    del 层表[文档]
            if 是顶 is not True:
                return None
            还到=None
            if 层.还原焦点 != None and 层.还原焦点.isConnected is True:
                还到=层.还原焦点
            elif len(主.层列)>0:
                还到=主.层列[-1].对话框
            if 还到 != None:
                焦点轮廓.无轮廓聚焦(还到)
            return None

        拆除.层=层
        return 拆除

