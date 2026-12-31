'记在日志里的原生操作上面的对象门面。调用方拥有求值器持久化'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 严格解码base64,紧凑json编码
lazy from .类型 import 参数错误,协议错误
lazy from .协议 import (
    尝试请求,请求问题消息,
    动作结果,应用程序结果,运行应用程序结果,发现应用程序结果,
    悬停结果,截图结果,显示结果,状态结果,窗口结果,能力结果,
    动作名结果,动作模式结果,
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

def 选项值(选项:dict|None,选项名:str)->object:
    '缺席与显式空都当成没有这个选项'
    if 选项 is None:
        return None
    return 选项.get(选项名)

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
    '动作结果只报是否已调度，不再报未核实'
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

def 坐标选项(方法:str,选项:dict|None)->dict:
    '''只留下 normalized，并按上游规则拒绝已退役的 relative。

    moveBy 只有 mouseMove 接受，且不能与 normalized 同时出现。'''
    位移=选项值(选项,'moveBy')
    if 位移 is not None:
        if 方法!='mouseMove':
            raise 参数错误(方法+' moveBy: 只有 mouseMove 接受 moveBy')
        if not isinstance(位移,bool):
            raise 参数错误(方法+' moveBy: 期望 boolean')
        if 位移 and 选项值(选项,'normalized') is not None:
            raise 参数错误(方法+' normalized: moveBy 时不要给 normalized')
    退役=选项值(选项,'relative')
    if 退役 is not None and 退役 is not False:
        if 位移:
            raise 参数错误(方法+' relative: moveBy 时不要给 relative')
        raise 参数错误(方法+' relative: '+坐标选项替换提示)
    归一化=选项值(选项,'normalized')
    return {} if 归一化 is None else {'normalized':归一化}

坐标选项替换提示='请改用 normalized 表示窗口坐标'#改名前的 relative 只在拒绝时说一次

def 系统输入选项(方法:str,选项:dict|None,能力:dict)->dict:
    '只有提供方声明了系统输入才转发 useSystemInput'
    用系统=选项值(选项,'useSystemInput')
    if 用系统 is not None and 能力['systemInput'] is not True:
        raise 参数错误(方法+' useSystemInput: 这些参数不接受该系统输入选项')
    return {} if 用系统 is None else {'useSystemInput':用系统}

class 应用程序表面:
    '应用程序范围或显式窗口上的观察与动作'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None,窗口标识:str|None,能力:dict):
        '钉住句柄与提供方能力。窗口标识缺省时从最近一次观察里选窗口'
        自身._派发=派发
        自身._汇聚=汇聚
        自身._句柄=句柄
        自身._进程号=进程号
        自身._窗口标识=窗口标识
        自身._能力=能力
        自身._最近观察=None

    def _快照参数(自身)->dict:
        '元素动作必须先读过这一面的树'
        if 自身._最近观察 is None:
            raise 参数错误('使用此表面之前请先读取 getAccessibilityTree')
        return {'appHandle':自身._句柄,'snapshotId':自身._最近观察['snapshotId']}

    def _范围参数(自身)->dict:
        '把应用句柄与显式窗口一起写进参数'
        参数={'appHandle':自身._句柄}
        if 自身._窗口标识 is not None:
            参数['windowId']=自身._窗口标识
        return 参数

    def _坐标快照参数(自身)->dict:
        '坐标输入只在快照仍覆盖同一窗口时才带上 snapshotId'
        if 自身._最近观察 is None:
            return {}
        记录窗口=自身._最近观察['windowId']
        if 记录窗口 is not None and 自身._窗口标识 is not None and 记录窗口!=自身._窗口标识:
            return {}
        return {'snapshotId':自身._最近观察['snapshotId']}

    def _要求辅助功能(自身):
        '应用级辅助功能不被支持时，要求改用窗口观察'
        if 自身._窗口标识 is None and 自身._能力['appLevelAccessibility'] is not True:
            raise 参数错误('当前平台不支持应用程序级辅助功能；请改为观察窗口')

    def _要求键盘(自身):
        '键盘输入只在提供方声明的作用域内可用'
        作用域='window' if 自身._窗口标识 is not None else 'app'
        if 作用域 not in 自身._能力['keyboard']:
            raise 参数错误('当前平台不支持该作用域的键盘输入')

    def show(自身)->dict:
        '取消隐藏并恢复最小化窗口，不请求激活'
        return 显示结果(调用(自身._派发,'show',自身._范围参数()))

    def getAccessibilityTree(自身,选项:object=None)->str:
        '读取新的辅助功能文本。菜单默认折叠'
        自身._要求辅助功能()
        自身._最近观察=None#失败不能留着旧树
        参数=自身._范围参数()
        for 选项名,参数名 in (('includeMenus','includeMenus'),('details','details'),('showDiff','showDiff'),
                ('maxElements','maxElements'),('maxDepth','maxDepth')):
            值=选项值(选项,选项名)
            if 值 is not None:
                参数[参数名]=值
        状态=状态结果(调用(自身._派发,'getState',参数))
        if 状态['appHandle']!=自身._句柄 or 状态['windowId']!=自身._窗口标识:
            raise 协议错误('原生观察属于另一个应用程序或窗口')
        if any(窗口['pid']!=自身._进程号 for 窗口 in 状态['windows']):
            raise 协议错误('原生窗口属于另一个应用程序')
        自身._最近观察=状态
        if 要发出(选项):
            发出文本(自身._汇聚,状态['tree'])#文本，不是整份状态对象
        return 状态['tree']

    def listActions(自身,元素标识:str)->list:
        '列出元素公布的动作名'
        自身._要求辅助功能()
        return 动作名结果(调用(自身._派发,'listActions',{**自身._快照参数(),'elementId':元素标识}))

    def getActionSchema(自身,动作名:str)->dict:
        '查询一个动作的参数模式，不需要先观察元素'
        return 动作模式结果(调用(自身._派发,'getActionSchema',{'action':动作名}))

    def performAction(自身,元素标识:str,动作名:str,参数:object=None)->dict:
        '执行元素公布的动作，可带一个直接 JSON 参数'
        自身._要求辅助功能()
        请求参数={**自身._快照参数(),'elementId':元素标识,'action':动作名}
        if 参数 is not None:
            请求参数['argument']=参数
        return 动作(自身._派发,'performAction',请求参数)

    def invoke(自身,元素标识:str)->dict:
        '执行元素的默认辅助功能动作'
        自身._要求辅助功能()
        return 动作(自身._派发,'invoke',{**自身._快照参数(),'elementId':元素标识})

    def setValue(自身,元素标识:str,新值:object)->dict:
        '设置观察到的控件值'
        自身._要求辅助功能()
        return 动作(自身._派发,'setValue',{**自身._快照参数(),'elementId':元素标识,'value':新值})

    def selectText(自身,元素标识:str,文本:str,选项:object=None)->dict:
        '选择唯一一段字面文本，或把光标放在它前面或后面'
        自身._要求辅助功能()
        参数={**自身._快照参数(),'elementId':元素标识,'text':文本}
        for 选项名 in ('prefix','suffix','selectionType'):
            值=选项值(选项,选项名)
            if 值 is not None:
                参数[选项名]=值
        return 动作(自身._派发,'selectText',参数)

    def typeText(自身,文本:str)->dict:
        '在当前焦点输入。取消可能留下已经输入的前缀'
        自身._要求键盘()
        return 动作(自身._派发,'typeText',{**自身._范围参数(),'text':文本})

    def paste(自身,文本:str,选项:object=None)->dict:
        '通过应用程序的标准粘贴命令粘贴文本或 HTML'
        自身._要求键盘()
        参数={**自身._范围参数(),'text':文本}
        格式=选项值(选项,'format')
        if 格式 is not None:
            参数['format']=格式
        return 动作(自身._派发,'paste',参数)

    def pressKey(自身,键:str,修饰键:object=None,选项:object=None)->dict:
        '按下并松开一次完整按键。键名与修饰键分开传'
        自身._要求键盘()
        参数={**自身._范围参数(),'key':键,'modifiers':list(修饰键) if 修饰键 is not None else []}
        参数.update(系统输入选项('pressKey',选项,自身._能力))
        return 动作(自身._派发,'pressKey',参数)

    def sendKeyEvent(自身,键:str,方向:str,选项:object=None)->dict:
        '只发一次按下或松开'
        自身._要求键盘()
        参数={**自身._范围参数(),'key':键,'direction':方向}
        参数.update(系统输入选项('sendKeyEvent',选项,自身._能力))
        return 动作(自身._派发,'sendKeyEvent',参数)

class 窗口表面(应用程序表面):
    '一个显式窗口。坐标与截图都在这个窗口上'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None,windowId:str,能力:dict):
        '钉住窗口标识'
        super().__init__(派发,汇聚,句柄,进程号,windowId,能力)
        自身.windowId=windowId

    def getScreenshot(自身,选项:object=None)->dict:
        '捕获选定窗口。使用返回的 mimeType，不要假设是 PNG'
        图像=截图结果(调用(自身._派发,'screenshot',自身._范围参数()))
        if 图像['windowId']!=自身._窗口标识:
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

    def mouseMove(自身,目标:object,选项:object=None)->dict:
        '把指针移到元素或坐标点，可改为发一次位移'
        归一化=坐标选项('mouseMove',选项)
        位移=选项值(选项,'moveBy')
        if 位移 is True:
            if not 是点(目标):
                raise 参数错误('mouseMove target: moveBy 需要 [dx, dy] 一对数')
            return 悬停结果(调用(自身._派发,'mouseMove',{
                'appHandle':自身._句柄,'windowId':自身._窗口标识,
                'x':目标[0],'y':目标[1],**归一化,'moveBy':True,
            }))
        if not 是点(目标):
            return 悬停结果(调用(自身._派发,'mouseMove',{
                **自身._快照参数(),'elementId':目标,**归一化,
            }))
        return 悬停结果(调用(自身._派发,'mouseMove',{
            **自身._坐标快照参数(),'appHandle':自身._句柄,'windowId':自身._窗口标识,
            'x':目标[0],'y':目标[1],**归一化,
        }))

    def toggleMouse(自身,按钮:str,方向:str,选项:object=None)->dict:
        '在当前指针位置按下或松开一个按钮，不移动指针'
        return 动作(自身._派发,'toggleMouse',{
            'appHandle':自身._句柄,'windowId':自身._窗口标识,
            'mouseButton':按钮,'direction':方向,
        })

    def click(自身,目标:object,选项:object=None)->dict:
        '点击元素或坐标点。右键与中键只支持单击'
        按钮='left' if 选项值(选项,'mouseButton') is None else 选项值(选项,'mouseButton')
        次数=1 if 选项值(选项,'clickCount') is None else 选项值(选项,'clickCount')
        if 按钮!='left' and 次数!=1:#只有左键能双击
            raise 参数错误('只支持左键双击')
        归一化=坐标选项('click',选项)
        修饰={'modifiers':list(选项值(选项,'modifiers'))} if 选项值(选项,'modifiers') is not None else {}
        按住={'holdMs':选项值(选项,'holdMs')} if 选项值(选项,'holdMs') is not None else {}
        if not 是点(目标):#元素目标始终写按钮与次数
            return 动作(自身._派发,'click',{
                **自身._快照参数(),**修饰,**按住,**归一化,'elementId':目标,
                **({} if 按钮=='left' else {'mouseButton':按钮}),
                **({} if 次数==1 else {'clickCount':次数}),
            })
        return 动作(自身._派发,'click',{
            **自身._坐标快照参数(),'appHandle':自身._句柄,'windowId':自身._窗口标识,
            'x':目标[0],'y':目标[1],'mouseButton':按钮,'clickCount':次数,**修饰,**按住,**归一化,
        })

    def scroll(自身,选项:dict)->dict:
        '在坐标点上滚动。至少一个增量非零'
        if 选项['deltaLinesX']==0 and 选项['deltaLinesY']==0:
            raise 参数错误('至少一个滚动量必须非零')
        return 动作(自身._派发,'scroll',{
            **自身._坐标快照参数(),'appHandle':自身._句柄,'windowId':自身._窗口标识,
            'x':选项['x'],'y':选项['y'],
            'deltaLinesX':选项['deltaLinesX'],'deltaLinesY':选项['deltaLinesY'],
            **坐标选项('scroll',选项),
        })

    def drag(自身,起点:object,终点:object,选项:object=None)->dict:
        '在同一个窗口里按住选定的按钮和修饰键拖拽'
        参数={
            **自身._坐标快照参数(),'appHandle':自身._句柄,'windowId':自身._窗口标识,
            'fromX':起点[0],'fromY':起点[1],'toX':终点[0],'toY':终点[1],
            **坐标选项('drag',选项),
        }
        按钮=选项值(选项,'mouseButton')
        if 按钮 is not None:
            参数['mouseButton']=按钮
        修饰=选项值(选项,'modifiers')
        if 修饰 is not None:
            参数['modifiers']=list(修饰)
        return 动作(自身._派发,'drag',参数)

class 应用程序(应用程序表面):
    '原生应用程序句柄。窗口发现与激活属于这一层'

    def __init__(自身,派发:可调用,汇聚:观察汇聚端|None,句柄:str,进程号:int|None,能力:dict):
        '钉住进程号、句柄与能力'
        super().__init__(派发,汇聚,句柄,进程号,None,能力)
        自身.pid=进程号
        自身.appHandle=句柄

    def launch(自身)->dict:
        '启动尚未运行的应用程序，不恢复窗口或文档'
        return 动作(自身._派发,'launchApp',{'appHandle':自身._句柄})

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

    def getWindow(自身,windowId:str)->窗口表面:
        '观察一个指定窗口，并先发出它的初始辅助功能状态'
        窗口=窗口表面(自身._派发,自身._汇聚,自身._句柄,自身._进程号,windowId,自身._能力)
        窗口.getAccessibilityTree()
        return 窗口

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

    def listApps(自身,选项:dict|None=None)->list:
        '列出正在运行的应用程序，选择器与上游同一套回落顺序'
        结果=[]
        for 应用 in 运行应用程序结果(调用(自身._派发,'listApps',{})):
            if 应用['id'] is not None:
                选择器=应用['id']
            elif 应用['bundleId'] is not None:
                选择器=应用['bundleId']
            elif 应用['pid'] is not None:
                选择器=str(应用['pid'])
            else:
                选择器=应用['name']
            结果.append({'id':选择器,'displayName':应用['name'],'isRunning':True,'pid':应用['pid']})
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
        能力=自身.getCapabilities({'emit':False})
        应用=应用程序(自身._派发,自身._汇聚,已选['appHandle'],已选['pid'],能力)
        应用.getAccessibilityTree()
        return 应用

def 创建计算机操作接口(派发:可调用,汇聚:观察汇聚端|None=None)->计算机操作接口:
    '用一次派发函数和可选观察汇聚端组装对象接口'
    return 计算机操作接口(派发,汇聚)
