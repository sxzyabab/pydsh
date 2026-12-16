'语音偏好：识别服务、识别语言与每家提供方的准备卡片'
from pywebbridge.元素 import div,label,option,p,select
from ...客户端.ui_基础界面组件 import 组件
from .音频 import 逐项
from .就绪度 import 就绪变了#共享就绪广播
from .麦克风选择器 import 麦克风选择器
from .样式_语音输入 import 样式模块
from .准备部件 import 所有样式,读取字段,识别错误段
from .准备卡片 import 准备卡片

__all__=['语音准备工作']


class 语音准备工作(组件):
    '识别偏好和每家提供方的准备卡片'
    __样式表__=所有样式
    必需份额=('就绪','configure')
    __监听事件__=(就绪变了,)

    def __init__(自身,属性):
        '只存保存状态'
        super().__init__(属性)
        自身.保存中=False#选择框禁用
        自身.错误=''
        自身.目录=None
        自身.传输错误=''
        自身.提供方列表=[]
        自身.选中标识=None
        自身.选中=None
        自身.当前语言=None
        自身.语言码列=[]
        自身.已连接=False

    def 读就绪(自身):
        '读共享就绪'
        return 自身.属性['就绪'].读快照()

    def 同步目录(自身):
        '这一轮的目录、选中与语言。子组件与描述读同一份'
        就绪=自身.读就绪()
        目录=就绪.目录
        自身.目录=目录
        自身.传输错误=''
        if 就绪.错误:
            自身.传输错误=就绪.错误
        if isinstance(目录,dict) is False:
            自身.提供方列表=[]
            自身.选中标识=None
            自身.选中=None
            自身.当前语言=None
            自身.语言码列=[]
            自身.已连接=False
            return
        自身.提供方列表=list(逐项(目录.get('providers')))
        自身.选中标识=读取字段(目录.get('selection'),'providerId')
        自身.选中=None
        for 提供方项 in 自身.提供方列表:
            if 读取字段(提供方项,'id')==自身.选中标识:
                自身.选中=提供方项
                break
        自身.当前语言=读取字段(目录.get('selection'),'language')
        自身.语言码列=list(逐项(读取字段(自身.选中,'languages')))
        自身.已连接=就绪.已连接 is True

    def 子组件(自身):
        '设备行与每家一张卡片。标识带上准备阶段，渲染器据此重建这一张'
        自身.同步目录()
        声明=[]
        if isinstance(自身.目录,dict):
            if 自身.属性.get('麦克风设备') is not None:
                声明.append(('麦克风',麦克风选择器,dict(自身.属性)))
            for 提供方项 in 自身.提供方列表:
                标识=读取字段(提供方项,'id')
                阶段=读取字段(读取字段(提供方项,'preparation'),'phase')
                声明.append(('卡片:'+str(标识)+'/'+str(阶段),准备卡片,{
                    'provider':提供方项,
                    'connected':自身.已连接,
                    'prepare':自身.属性.get('prepare'),
                    'cancelPreparation':自身.属性.get('cancelPreparation'),
                }))
        return tuple(声明)

    def 渲染(自身):
        '偏好选择器和各提供方卡片'
        自身.同步目录()
        子节点=[]
        #有目录时画设备、识别服务、语言和各家准备卡片
        if isinstance(自身.目录,dict):
            设备坑=None
            if 自身.属性.get('麦克风设备') is not None:
                设备坑=自身.取坑('麦克风')
            不能改=自身.已连接 is False or 自身.保存中
            服务值='' if 自身.选中标识 is None else str(自身.选中标识)
            服务属性={'已变更时':自身.改提供方}
            if 不能改:
                服务属性['disabled']=True
            服务项=[]
            for 提供方项 in 自身.提供方列表:
                值='' if 读取字段(提供方项,'id') is None else str(
                    读取字段(提供方项,'id'))
                名='' if 读取字段(提供方项,'name') is None else str(
                    读取字段(提供方项,'name'))
                项属性={'value':值}
                if 值==服务值:
                    项属性['selected']=True
                服务项.append(option(项属性,名))
            服务=select(服务属性,*服务项)
            语言值='' if 自身.当前语言 is None else str(自身.当前语言)
            语言属性={'已变更时':自身.改语言}
            if 不能改:
                语言属性['disabled']=True
            语言名={
                'auto':'自动识别','zh':'中文','en':'英语',
                'yue':'粤语','ja':'日语','ko':'韩语',
            }
            语言项=[]
            for 语言码 in 自身.语言码列:
                值='' if 语言码 is None else str(语言码)
                项属性={'value':值}
                if 值==语言值:
                    项属性['selected']=True
                语言项.append(option(
                    项属性,
                    语言名[语言码] if 语言码 in 语言名 else 值))
            语言=select(语言属性,*语言项)
            if 读取字段(自身.选中,'location')=='cloud':
                说明文='音频将发送至所选云端服务。'
            else:
                说明文=('音频在运行 DSH 的机器上识别。需要下载模型时，'
                    '请确保该机器能访问所选下载源及其文件服务。'
                    '如需代理，请在该机器上配置。')
            偏好子=[]
            if 设备坑 != None:
                偏好子.append(设备坑)
            偏好子.append(label({},'识别服务',服务))
            偏好子.append(label({},'识别语言',语言))
            偏好子.append(p({},说明文))
            if 自身.错误!='':
                偏好子.append(识别错误段(自身.错误))
            子节点.append(div({
                'class':'preferences',
                'data-dsh-css':样式模块,
            },*偏好子))
            for 提供方项 in 自身.提供方列表:
                卡片坑=自身.取坑('卡片:'+str(读取字段(提供方项,'id')))
                if 卡片坑 != None:
                    子节点.append(卡片坑)
        else:
            #还没有目录时只显示正在读取
            子节点.append(p({'role':'status'},'正在读取识别服务…'))
        #传输失败单独写在卡片后面
        if 自身.传输错误!='':
            子节点.append(识别错误段(自身.传输错误))
        return div({'style':'display:contents'},*子节点)

    def 配置(自身,补丁):
        '保存偏好。失败写到错误行'
        自身.保存中=True
        自身.错误=''
        自身.刷新()
        try:
            自身.属性['configure'](补丁)
        except Exception as 失败:
            自身.错误=str(失败)
        自身.保存中=False
        自身.刷新()

    def 改提供方(自身,事件):
        '写入 providerId'
        目标=读取字段(事件,'target')
        自身.配置({'providerId':读取字段(目标,'value')})

    def 改语言(自身,事件):
        '写入 language'
        目标=读取字段(事件,'target')
        自身.配置({'language':读取字段(目标,'value')})
