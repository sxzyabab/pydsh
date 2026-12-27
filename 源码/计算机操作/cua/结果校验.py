'原生结果的校验：窗口、应用程序、状态、截图与动作回执'
from __future__ import annotations
from collections.abc import Callable as 可调用
from .应用程序类型 import 应用程序授权
from .校验基元 import (
    字段,非空字符串,任意字符串,标识检查,进程检查,任意数检查,非负数检查,正数检查,
    检查真,检查假,检查可空布尔,检查布尔,检查字面,检查枚举,检查字符串数组,检查图像64,检查摘要,
    对象结果,检查对象,检查联合,要求,请求问题消息,协议错误,问题,收到类型,
    图像类型表,悬停路线表,
)

__all__=[
    '边界字段','正边界字段','检查边界','窗口项字段','检查窗口项','检查窗口数组','窗口结果',
    '应用程序结果','运行应用程序结果','发现应用程序结果','检查状态窗口','状态结果',
    '截图字段','收下截图','原生截图结果','截图结果','能力结果','动作结果','悬停结果','显示结果','授权结果',
    '动作名结果','动作模式结果',
]

边界字段={
    'x':字段(任意数检查,期望='number'),
    'y':字段(任意数检查,期望='number'),
    'width':字段(非负数检查,期望='number'),
    'height':字段(非负数检查,期望='number'),
}
正边界字段={#截图当时的窗口尺寸必须非零
    'x':字段(任意数检查,期望='number'),
    'y':字段(任意数检查,期望='number'),
    'width':字段(正数检查,期望='number'),
    'height':字段(正数检查,期望='number'),
}

def 检查边界(正尺寸:bool)->可调用:
    '普通边界或截图用的正尺寸边界'
    字段表=正边界字段 if 正尺寸 else 边界字段
    def 检查(输入值:object,路径:list)->list:
        '检查边界对象'
        问题列表,结果=对象结果(输入值,路径,字段表,False)#允许随后被结果模式剥掉未知键
        if len(问题列表)>0:
            return 问题列表
        return []
    return 检查

窗口项字段={
    'windowId':字段(标识检查,期望='number'),
    'pid':字段(进程检查,期望='number'),
    'appName':字段(任意字符串,期望='string'),
    'title':字段(任意字符串,期望='string'),
    'bounds':字段(检查边界(False),期望='object'),
    'isOnScreen':字段(检查布尔,期望='boolean'),
    'onCurrentSpace':字段(检查可空布尔,期望='boolean',可空=True),#空表示未知
}

def 检查窗口项(输入值:object,路径:list)->tuple:
    '一个窗口记录'
    问题列表,_矛盾,结果=检查对象(输入值,路径,窗口项字段,False)
    if 结果 is not None and 'bounds' in 结果:
        边界问题,边界=对象结果(输入值['bounds'],路径+['bounds'],边界字段,False)
        if len(边界问题)==0:
            结果['bounds']=边界
    if len(问题列表)>0:
        return 问题列表,None
    return [],结果

def 检查窗口数组(输入值:object,路径:list)->tuple:
    '窗口数组'
    if not isinstance(输入值,list):
        return [问题('invalid_type',路径,'输入无效：期望 array，收到 '+收到类型(输入值))],None
    问题列表=[]
    结果=[]
    下标=0
    for 窗口项 in 输入值:
        窗口问题,窗口=检查窗口项(窗口项,路径+[下标])
        问题列表.extend(窗口问题)
        if len(窗口问题)==0:
            结果.append(窗口)
        下标+=1
    if len(问题列表)>0:
        return 问题列表,None
    return [],结果

def 窗口结果(输入值:object)->list:
    '校验当前窗口和它们的全局点边界'
    问题列表,结果=检查窗口数组(输入值,[])
    return 要求(问题列表,结果)

def 应用程序结果(输入值:object,允许空进程:bool=False)->dict:
    '选择成功后的进程身份。允许空进程时，尚未启动的选择可以没有 pid'
    字段表={
        'appHandle':字段(非空字符串,期望='string'),
        'pid':字段(进程检查,期望='number',可空=允许空进程),
        'name':字段(任意字符串,期望='string'),
        'bundleId':字段(任意字符串,必填=False,期望='string'),
    }
    问题列表,结果=对象结果(输入值,[],字段表,False)#剥掉授权等旁路字段
    return 要求(问题列表,结果)

def 运行应用程序结果(输入值:object)->list:
    '辅助进程返回的正在运行的应用程序'
    if not isinstance(输入值,list):
        raise 协议错误('原生结果无效')
    字段表={
        'pid':字段(进程检查,期望='number',可空=True),
        'name':字段(任意字符串,期望='string'),
        'id':字段(任意字符串,必填=False,期望='string',可空=True),
        'bundleId':字段(任意字符串,必填=False,期望='string',可空=True),
    }
    结果=[]
    下标=0
    for 应用项 in 输入值:
        问题列表,收下=对象结果(应用项,[下标],字段表,False)
        if len(问题列表)>0:
            raise 协议错误(请求问题消息(问题列表) or '原生结果无效')
        结果.append({
            'id':收下['id'] if 'id' in 收下 else None,
            'name':收下['name'],
            'bundleId':收下['bundleId'] if 'bundleId' in 收下 else None,
            'pid':收下['pid'] if 'pid' in 收下 else None,
        })
        下标+=1
    return 结果

def 发现应用程序结果(输入值:object)->list:
    '已安装应用程序。正在运行和已停止的记录必须能区分'
    if not isinstance(输入值,list):
        raise 协议错误('原生结果无效')
    身份={
        'id':字段(非空字符串,期望='string'),
        'displayName':字段(任意字符串,期望='string'),
        'path':字段(非空字符串,期望='string'),
    }
    运行中=dict(身份)
    运行中['isRunning']=字段(检查真,期望='boolean',字面=True)
    运行中['pid']=字段(进程检查,期望='number')
    停止规格=dict(身份)
    停止规格['isRunning']=字段(检查假,期望='boolean',字面=False)
    结果=[]
    下标=0
    for 应用项 in 输入值:
        问题列表,收下=检查联合(应用项,[下标],[运行中,停止规格])
        if len(问题列表)>0 or 收下 is None:
            raise 协议错误(请求问题消息(问题列表) or '原生结果无效')
        结果.append(收下)
        下标+=1
    return 结果

def 检查状态窗口(输入值:object,路径:list)->list:
    '状态里的窗口数组只贡献问题，对象由状态结果另行收下'
    问题列表,_窗口=检查窗口数组(输入值,路径)
    return 问题列表

def 状态结果(输入值:object)->dict:
    '带窗口和进程身份的观察，用来拒绝过期目标'
    字段表={
        'appHandle':字段(非空字符串,期望='string'),
        'pid':字段(进程检查,期望='number'),
        'windowId':字段(标识检查,期望='number',可空=True),#空表示没有选定
        'focusedWindowId':字段(标识检查,必填=False,期望='number',可空=True),
        'snapshotId':字段(非空字符串,期望='string'),
        'tree':字段(任意字符串,期望='string'),
        'windows':字段(检查状态窗口,期望='array'),
        'truncated':字段(检查布尔,期望='boolean'),
    }
    问题列表,_矛盾,结果=检查对象(输入值,[],字段表,False)
    if 结果 is not None and isinstance(输入值,dict) and 'windows' in 输入值 and len([问题项 for 问题项 in 问题列表 if 'windows' in 问题项.路径])==0:
        _窗口问题,窗口=检查窗口数组(输入值['windows'],['windows'])
        if _窗口问题 is not None and len(_窗口问题)==0:
            结果['windows']=窗口
    return 要求(问题列表,结果)

def 截图字段(图像类型检查:可调用,坐标空间:str)->dict:
    '原生 PNG 或模型请求图像'
    return {
        'mimeType':字段(图像类型检查,期望='string'),
        'data':字段(检查图像64,期望='string'),
        'pixelWidth':字段(标识检查,期望='number'),
        'pixelHeight':字段(标识检查,期望='number'),
        'windowId':字段(标识检查,期望='number'),
        'bounds':字段(检查边界(True),期望='object'),
        'coordinateSpace':字段(检查字面(坐标空间),期望='string',字面=坐标空间),
    }

def 收下截图(输入值:object,字段表:dict)->dict:
    '校验截图并替换边界为已知字段'
    问题列表,_矛盾,结果=检查对象(输入值,[],字段表,False)
    if 结果 is not None and isinstance(输入值,dict) and 'bounds' in 输入值:
        边界问题,边界=对象结果(输入值['bounds'],['bounds'],正边界字段,False)
        if len(边界问题)==0 and len([问题项 for 问题项 in 问题列表 if len(问题项.路径)>0 and 问题项.路径[0]=='bounds'])==0:
            结果['bounds']=边界
    return 要求(问题列表,结果)

def 原生截图结果(输入值:object)->dict:
    '宿主准备图像之前的原始 PNG 和窗口点几何'
    return 收下截图(输入值,截图字段(检查字面('image/png'),'window-points'))

def 截图结果(输入值:object)->dict:
    '编码后的模型请求图像。缺省输入坐标用这里的像素尺寸'
    return 收下截图(输入值,截图字段(检查枚举(图像类型表),'screenshot-pixels'))

def 能力结果(输入值:object)->dict:
    '报告权限，不打开系统权限对话框'
    权限字段={
        'accessibility':字段(检查布尔,期望='boolean'),
        'screenRecording':字段(检查布尔,期望='boolean'),
    }
    def 检查权限(权限值:object,路径:list)->list:
        '权限对象'
        问题列表,_矛盾,结果=检查对象(权限值,路径,权限字段,False)
        if len(问题列表)>0:
            return 问题列表
        return []
    def 检查键盘作用域(键盘值:object,路径:list)->list:
        '键盘输入支持的作用域数组'
        问题列表=检查字符串数组(键盘值,路径)
        if len(问题列表)>0:
            return 问题列表
        for 下标,作用域 in enumerate(键盘值):
            if 作用域 not in ('app','window'):
                问题列表.append(问题('invalid_value',路径+[下标],'选项无效：期望 app 或 window'))
        return 问题列表
    字段表={
        'platform':字段(任意字符串,期望='string'),
        'permissions':字段(检查权限,期望='object'),
        'appLevelAccessibility':字段(检查布尔,期望='boolean'),
        'systemInput':字段(检查布尔,必填=False,期望='boolean'),
        'keyboard':字段(检查键盘作用域,期望='array'),
        'sessionLocked':字段(检查可空布尔,期望='boolean',可空=True),#空表示没核实到控制台会话
        'methods':字段(检查字符串数组,期望='array'),
        'coordinateSpace':字段(检查字面('screenshot-pixels'),期望='string',字面='screenshot-pixels'),
        'browser':字段(检查假,期望='boolean',字面=False),#没有浏览器列表
    }
    问题列表,_矛盾,结果=检查对象(输入值,[],字段表,False)
    if 结果 is not None and isinstance(输入值,dict) and 'permissions' in 输入值:
        权限问题,权限=对象结果(输入值['permissions'],['permissions'],权限字段,False)
        if len(权限问题)==0:
            结果['permissions']=权限
    return 要求(问题列表,结果)

def 动作结果(输入值:object)->dict:
    '动作已经送到原生调度。前台变化可缺席，也可显式为 null'
    字段表={
        'dispatched':字段(检查布尔,期望='boolean'),
        'foregroundChanged':字段(检查可空布尔,必填=False,期望='boolean',可空=True),
    }
    问题列表,结果=对象结果(输入值,[],字段表,False)
    return 要求(问题列表,结果)

def 动作名结果(输入值:object)->list:
    '元素公布的动作名数组；可以为空'
    问题列表=检查字符串数组(输入值,[])
    return 要求(问题列表,输入值)

def 动作模式结果(输入值:object)->dict:
    '一个动作的参数模式。原生提供方负责嵌套定义，这里只认外层骨架'
    if not isinstance(输入值,dict):
        raise 协议错误('动作模式无效')
    字段表={
        'type':字段(检查字面('object'),期望='string',字面='object'),
        'properties':字段(lambda 值,路径: [] if isinstance(值,dict) else [问题('invalid_type',路径,'输入无效：期望 object，收到 '+收到类型(值))],期望='object'),
        'required':字段(检查字符串数组,期望='array'),
    }
    问题列表,结果=对象结果(输入值,[],字段表,False)
    return 要求(问题列表,结果)

def 悬停结果(输入值:object)->dict:
    '悬停走了哪条路线，以及是否请求了系统指针移动'
    字段表={
        'dispatched':字段(检查布尔,期望='boolean'),
        'foregroundChanged':字段(检查可空布尔,必填=False,期望='boolean',可空=True),
        'hoverRoute':字段(检查枚举(悬停路线表),期望='string'),
        'systemPointerMoved':字段(检查布尔,期望='boolean'),
    }
    问题列表,结果=对象结果(输入值,[],字段表,False)
    return 要求(问题列表,结果)

def 显示结果(输入值:object)->dict:
    '后台恢复调度和采样到的前台变化。空表示当时观察不到'
    字段表={
        'dispatched':字段(检查布尔,期望='boolean'),
        'windowId':字段(标识检查,期望='number',可空=True),
        'foregroundChanged':字段(检查可空布尔,必填=False,期望='boolean',可空=True),
    }
    问题列表,结果=对象结果(输入值,[],字段表,False)
    return 要求(问题列表,结果)

def 授权结果(输入值:object)->应用程序授权:
    '原生身份。观察和输入之前就要准入'
    if not isinstance(输入值,dict) or 'authorization' not in 输入值:
        raise 协议错误('应用程序授权无效')
    字段表={
        'id':字段(检查摘要,期望='string'),
        'name':字段(任意字符串,期望='string'),
        'executablePath':字段(非空字符串,期望='string'),
        'persistable':字段(检查布尔,期望='boolean'),
    }
    问题列表,结果=对象结果(输入值['authorization'],['authorization'],字段表,False)
    收下=要求(问题列表,结果)
    return 应用程序授权(收下['id'],收下['name'],收下['executablePath'],收下['persistable'])
