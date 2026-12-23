'记在日志里的原生操作上面的对象门面。调用方拥有求值器持久化'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 严格解码base64,紧凑json编码
from .协议 import (
    尝试请求,请求问题消息,参数错误,协议错误,
    动作结果,应用程序结果,运行应用程序结果,发现应用程序结果,
    悬停结果,截图结果,显示结果,状态结果,窗口结果,能力结果,
)
if 仅类型检查:
    from .类型 import 观察汇聚端
__all__=['创建计算机操作接口','应用程序表面','窗口表面','应用程序','计算机操作接口']

键名={#xdotool 风格修饰键到原生名
    'cmd':'command','command':'command','super':'command','Super_L':'command','Super_R':'command',
    'ctrl':'control','control':'control','Control_L':'control','Control_R':'control',
    'alt':'option','option':'option','Alt_L':'option','Alt_R':'option',
    'shift':'shift','Shift_L':'shift','Shift_R':'shift','fn':'fn',
}

def 键和弦(和弦:str)->tuple:
    '把加号和弦拆成键名和修饰键。单独的加号也是键名'
    部分=和弦.split('+')
    主键名=部分.pop() if len(部分)>0 else ''
    if 主键名=='' and len(部分)>0 and 部分[-1]=='':#连续加号表示加号键
        主键名='+'
        部分.pop()
    if not 主键名:
        raise 参数错误('组合键必须以键名结尾')
    修饰=[]
    for 修饰段 in 部分:
        if 修饰段 not in 键名:
            raise 参数错误('不支持的修饰键：'+修饰段)
        修饰.append(键名[修饰段])
    return 主键名,修饰

def 选项值(选项:object,选项名:str)->object:
    '缺席与显式空都当成没有这个选项'
    if 选项 is None:
        return None
    if isinstance(选项,dict):
        if 选项名 not in 选项:
            return None
        return 选项[选项名]
    if not hasattr(选项,选项名):
        return None
    return getattr(选项,选项名)

def 要发出(选项:object)->bool:
    '只有显式 false 才不发给汇聚端'
    return 选项值(选项,'emit') is not False

def 是点(目标:object)->bool:
    '坐标目标是两个数'
    return isinstance(目标,(list,tuple)) and len(目标)==2

def 调用(派发:可调用,方法:str,参数:dict)->object:
    '先按操作模式检查，失败说明只讲参数'
    成功,数据,问题列表=尝试请求({'method':方法,'params':参数})
    if not 成功:
        raise 参数错误(方法+' '+请求问题消息(问题列表))
    return 派发(数据)

def 动作(派发:可调用,方法:str,参数:dict)->dict:
    '动作结果必须是已调度且未核实'
    return 动作结果(调用(派发,方法,参数))

def 发出文本(汇聚:观察汇聚端|None,文本值:str):
    '把文本交给汇聚端'
    if 汇聚 is None:
        return
    汇聚.text(文本值)

def 发出图像(汇聚:观察汇聚端|None,截图:dict):
    '把图像交给汇聚端'
    if 汇聚 is None:
        return
    汇聚.image(截图)

class 应用程序表面:
    '应用程序范围或显式窗口上的观察与动作'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None,窗口标识:int|None=None):
        '钉住句柄。窗口标识缺省时从最近一次观察里选窗口'
        自身._派发=派发
        自身._汇聚=汇聚
        自身._句柄=句柄
        自身._进程号=进程号
        自身._窗口标识=窗口标识
        自身._最近观察=None

    def _快照参数(自身)->dict:
        '元素动作必须先读过这一面的树'
        if 自身._最近观察 is None:
            raise 参数错误('使用此表面之前请先读取 getAXState')
        return {'appHandle':自身._句柄,'snapshotId':自身._最近观察['snapshotId']}

    def _窗口(自身)->int:
        '显式窗口优先，否则用焦点上的非零窗口，再否则必须恰好一个'
        if 自身._窗口标识 is not None:
            return 自身._窗口标识
        窗口列表=None
        if 自身._最近观察 is not None:
            窗口列表=[窗口 for 窗口 in 自身._最近观察['windows'] if 窗口['isOnScreen'] and 窗口['bounds']['width']>0 and 窗口['bounds']['height']>0]
        焦点=None
        if 窗口列表 is not None:
            for 窗口 in 窗口列表:
                if 窗口['windowId']==自身._最近观察.get('focusedWindowId'):
                    焦点=窗口
                    break
        if 焦点 is not None:
            return 焦点['windowId']
        if 窗口列表 is None or len(窗口列表)!=1:
            raise 参数错误('此操作之前请先用 app.getWindows() 和 app.getWindow(windowId) 选择窗口')
        return 窗口列表[0]['windowId']

    def show(自身)->dict:
        '取消隐藏并恢复最小化窗口，不请求激活'
        参数={'appHandle':自身._句柄}
        if 自身._窗口标识 is not None:
            参数['windowId']=自身._窗口标识
        return 显示结果(调用(自身._派发,'show',参数))

    def getAXState(自身,选项:object=None)->str:
        '读取新的辅助功能文本。菜单默认折叠'
        自身._最近观察=None#失败不能留着旧树
        参数={'appHandle':自身._句柄}
        if 自身._窗口标识 is not None:
            参数['windowId']=自身._窗口标识
        if 选项值(选项,'includeMenus') is not None:
            参数['includeMenus']=选项值(选项,'includeMenus')
        if 选项值(选项,'details') is not None:
            参数['details']=选项值(选项,'details')
        状态=状态结果(调用(自身._派发,'getState',参数))
        期望窗口=自身._窗口标识 if 自身._窗口标识 is not None else None
        if 状态['appHandle']!=自身._句柄 or 状态['pid']!=自身._进程号 or 状态['windowId']!=期望窗口:
            raise 协议错误('原生观察属于另一个应用程序或窗口')
        if any(窗口['pid']!=自身._进程号 for 窗口 in 状态['windows']):
            raise 协议错误('原生窗口属于另一个应用程序')
        自身._最近观察=状态
        if 要发出(选项):
            发出文本(自身._汇聚,状态['tree'])#文本，不是整份状态对象
        return 状态['tree']

    def getScreenshot(自身,选项:object=None)->dict:
        '捕获选定窗口。使用返回的 mimeType，不要假设是 PNG'
        if 自身._最近观察 is None:
            自身.getAXState({'emit':False})#先读，不重复发出
        目标=自身._窗口()
        图像=截图结果(调用(自身._派发,'screenshot',{'appHandle':自身._句柄,'windowId':目标}))
        if 图像['windowId']!=目标:
            raise 协议错误('原生截图属于另一个窗口')
        截图={
            'bytes':严格解码base64(图像['data']),
            'mimeType':图像['mimeType'],
            'pixelWidth':图像['pixelWidth'],
            'pixelHeight':图像['pixelHeight'],
            'windowId':图像['windowId'],
        }
        if 要发出(选项):
            发出图像(自身._汇聚,截图)
        return 截图

    def getAXStateAndScreenshot(自身,选项:object=None)->dict:
        '先读辅助功能再截图。两次观察不是原子的'
        状态=自身.getAXState(选项)
        return {'state':状态,'screenshot':自身.getScreenshot(选项)}

    def hover(自身,目标:int|list|tuple,选项:object=None)->dict:
        '优先用辅助功能的备用界面，否则移动系统指针且不按下'
        参数=自身._快照参数()
        if 选项值(选项,'relative') is not None:#元素索引带上会在模式里被拒绝
            参数['relative']=选项值(选项,'relative')
        if not 是点(目标):
            参数['elementIndex']=目标
        else:
            参数['windowId']=自身._窗口()
            参数['x']=目标[0]
            参数['y']=目标[1]
        return 悬停结果(调用(自身._派发,'hover',参数))

    def click(自身,目标:int|list|tuple,选项:object=None)->dict:
        '点击元素索引或截图局部坐标'
        按钮='left' if 选项值(选项,'mouseButton') is None else 选项值(选项,'mouseButton')
        次数=1 if 选项值(选项,'clickCount') is None else 选项值(选项,'clickCount')
        if 按钮!='left' and 次数!=1:#只有左键能双击
            raise 参数错误('只支持左键双击')
        参数=自身._快照参数()
        if 选项值(选项,'modifiers') is not None:
            参数['modifiers']=list(选项值(选项,'modifiers'))
        if 选项值(选项,'relative') is not None:
            参数['relative']=选项值(选项,'relative')
        if not 是点(目标):
            参数['elementIndex']=目标
            if 按钮!='left':
                参数['mouseButton']=按钮
            if 次数!=1:
                参数['clickCount']=次数
        else:#坐标始终写按钮和次数
            参数['windowId']=自身._窗口()
            参数['x']=目标[0]
            参数['y']=目标[1]
            参数['mouseButton']=按钮
            参数['clickCount']=次数
        return 动作(自身._派发,'click',参数)

    def setValue(自身,索引:int,新值:str)->dict:
        '设置观察到的控件值'
        参数=自身._快照参数()
        参数['elementIndex']=索引
        参数['value']=新值
        return 动作(自身._派发,'setValue',参数)

    def selectText(自身,索引:int,文本:str,选项:object=None)->dict:
        '选择唯一一段字面文本，或把光标放在它前面或后面'
        参数=自身._快照参数()
        参数['elementIndex']=索引
        参数['text']=文本
        if 选项值(选项,'prefix') is not None:
            参数['prefix']=选项值(选项,'prefix')
        if 选项值(选项,'suffix') is not None:
            参数['suffix']=选项值(选项,'suffix')
        if 选项值(选项,'selectionType') is not None:
            参数['selectionType']=选项值(选项,'selectionType')
        return 动作(自身._派发,'selectText',参数)

    def performSecondaryAction(自身,索引:int,动作名:str)->dict:
        '调用观察到的元素公布的动作。raise 会激活应用程序'
        参数=自身._快照参数()
        参数['elementIndex']=索引
        参数['action']=动作名
        return 动作(自身._派发,'performSecondaryAction',参数)

    def scroll(自身,选项:dict)->dict:
        '在截图局部的点或整数比例上滚动。至少一个增量非零'
        if 选项['deltaLinesX']==0 and 选项['deltaLinesY']==0:
            raise 参数错误('至少一个滚动量必须非零')
        参数=自身._快照参数()
        参数['windowId']=自身._窗口()
        参数['x']=选项['x']
        参数['y']=选项['y']
        参数['deltaLinesX']=选项['deltaLinesX']
        参数['deltaLinesY']=选项['deltaLinesY']
        if 'relative' in 选项 and 选项['relative'] is not None:
            参数['relative']=选项['relative']
        return 动作(自身._派发,'scroll',参数)

    def drag(自身,起点:list|tuple,终点:list|tuple,选项:object=None)->dict:
        '在同一个窗口里按住选定的按钮和修饰键拖拽'
        参数=自身._快照参数()
        参数['windowId']=自身._窗口()
        参数['fromX']=起点[0]
        参数['fromY']=起点[1]
        参数['toX']=终点[0]
        参数['toY']=终点[1]
        if 选项值(选项,'relative') is not None:
            参数['relative']=选项值(选项,'relative')
        if 选项值(选项,'mouseButton') is not None:
            参数['mouseButton']=选项值(选项,'mouseButton')
        if 选项值(选项,'modifiers') is not None:
            参数['modifiers']=list(选项值(选项,'modifiers'))
        return 动作(自身._派发,'drag',参数)

class 窗口表面(应用程序表面):
    '一个显式窗口。键盘操作仍跟随焦点，留在应用程序上'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None,windowId:int):
        '钉住窗口标识'
        super().__init__(派发,汇聚,句柄,进程号,windowId)
        自身.windowId=windowId

class 应用程序(应用程序表面):
    '原生应用程序句柄。截图和坐标沿用最近一次辅助功能观察选出的窗口'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None):
        '钉住进程号和句柄'
        super().__init__(派发,汇聚,句柄,进程号,None)
        自身.pid=进程号
        自身.appHandle=句柄

    def activate(自身)->dict:
        '显式激活。可能改变用户的焦点应用程序和空间'
        return 动作(自身._派发,'activate',{'appHandle':自身._句柄})

    def getWindows(自身,选项:object=None)->list:
        '列出当前窗口'
        窗口=窗口结果(调用(自身._派发,'listWindows',{'appHandle':自身._句柄}))
        if any(窗口项['pid']!=自身._进程号 for 窗口项 in 窗口):
            raise 协议错误('原生窗口属于另一个应用程序')
        if 要发出(选项):
            发出文本(自身._汇聚,紧凑json编码(窗口))
        return 窗口

    def getWindow(自身,windowId:int)->窗口表面:
        '观察一个指定窗口，并先发出它的初始辅助功能状态'
        窗口=窗口表面(自身._派发,自身._汇聚,自身._句柄,自身._进程号,windowId)
        窗口.getAXState()
        return 窗口

    def typeText(自身,文本:str)->dict:
        '在当前焦点输入。取消可能留下已经输入的前缀'
        return 动作(自身._派发,'typeText',{'appHandle':自身._句柄,'text':文本})

    def paste(自身,文本:str,选项:object=None)->dict:
        '通过应用程序的标准粘贴命令粘贴文本或 HTML'
        参数={'appHandle':自身._句柄,'text':文本}
        if 选项值(选项,'format') is not None:
            参数['format']=选项值(选项,'format')
        return 动作(自身._派发,'paste',参数)

    def pressKey(自身,和弦文本:str)->dict:
        '在当前焦点发送按键或和弦'
        键名,修饰=键和弦(和弦文本)
        return 动作(自身._派发,'pressKey',{'appHandle':自身._句柄,'key':键名,'modifiers':修饰})

class 计算机操作接口:
    '原生应用程序接口。调用方拥有全局绑定和变量持久化'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None):
        '记下派发和可选汇聚端'
        自身._派发=派发
        自身._汇聚=汇聚

    def getCapabilities(自身,选项:object=None)->dict:
        '查看权限，不发起权限请求'
        结果=能力结果(调用(自身._派发,'getCapabilities',{}))
        if 要发出(选项):
            发出文本(自身._汇聚,紧凑json编码(结果))
        return 结果

    def listApps(自身,选项:object=None)->list:
        '列出正在运行的应用程序'
        结果=[]
        for 应用 in 运行应用程序结果(调用(自身._派发,'listApps',{})):
            标识=应用['bundleId'] if 应用.get('bundleId') else str(应用['pid'])
            结果.append({'id':标识,'displayName':应用['name'],'isRunning':True,'pid':应用['pid']})
        if 要发出(选项):
            发出文本(自身._汇聚,紧凑json编码(结果))
        return 结果

    def findApps(自身,查询:str,选项:object=None)->list:
        '按名称、包标识或绝对路径搜索已安装应用程序，不启动'
        结果=发现应用程序结果(调用(自身._派发,'findApps',{'query':查询}))
        if 要发出(选项):
            发出文本(自身._汇聚,紧凑json编码(结果))
        return 结果

    def getState(自身,选项:object=None)->dict:
        '发现应用程序。浏览器列表保持为空'
        结果={'apps':自身.listApps({'emit':False}),'browsers':[]}#不把内部列表再发一次
        if 要发出(选项):
            发出文本(自身._汇聚,紧凑json编码(结果))
        return 结果

    def getApp(自身,选择器:str)->应用程序:
        '选择应用程序，取得同意，必要时在后台启动，并发出初始辅助功能状态'
        已选=应用程序结果(调用(自身._派发,'getApp',{'selector':选择器}))
        应用=应用程序(自身._派发,自身._汇聚,已选['appHandle'],已选['pid'])
        应用.getAXState()
        return 应用

def 创建计算机操作接口(派发:可调用,汇聚:观察汇聚端|None=None)->计算机操作接口:
    '用一次派发函数和可选观察汇聚端组装对象接口'
    return 计算机操作接口(派发,汇聚)
