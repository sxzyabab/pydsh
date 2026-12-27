'计算机操作的共享执行、应用程序同意和对象运行时。平台提供方负责原生执行'
from __future__ import annotations
import base64,json,os,re,tempfile,threading
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field,field_validator
from ...依赖.工具 import 聚合错误,获取内部数据,设置内部数据
from ...工具.原子写入 import 写锁工具
from ...内核.工具 import 外部声明,构造外部定义
from ...计算机操作.计算机操作 import 计算机操作提供方名
from ...附件.附件 import 准入编码图像批次
from ...基础设施.通用工具 import 紧凑json编码
from ...会话.工具_会话控制 import 工具上下文不可用错误
from .原生客户端 import 原生错误,原生客户端,字节流
from .应用程序访问 import 应用程序访问
from ...配置.配置 import 页面策略
from .应用程序类型 import 访问选项
from .协议 import 请求,请求模式,应用程序结果,授权结果,状态结果,窗口结果,原生截图结果,协议错误
from .坐标 import 计算机操作坐标
from .类型 import 原生运行配置,应用程序许可
from . import (
    校验基元,操作参数,结果校验,模式,原生客户端 as 原生客户端模块,
    坐标,应用程序类型,桥接,应用程序访问 as 应用程序访问模块,接口,类型,协议,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...附件.附件 import 附件插件,请求图像附件
    from ...配置.配置 import 设置提供方
    from ...模型后端.llm import 语言模型运行时

__all__=['计算机操作配置','计算机操作后端','安装计算机操作','字节流','原生运行配置','应用程序许可','整数上限']

@数据类(frozen=True)
class 操作所有者:
    '一个智能体的关闭器、纤程释放器和坐标'
    关闭:object
    释放:object
    坐标:object

@数据类(frozen=True)
class 调用范围:
    '一次原生调用带上的智能体、调用号、连接和坐标'
    智能体:object
    调用号:object
    原生客户端:object
    坐标:object

整数上限=2**31-1#有符号 32 位上界
摘要64=re.compile(r'^[a-f0-9]{64}$')

def 读取易失(字段:object)->object:
    '列表和字符串本身就是值；只有其余对象的 get 才是易失读取'
    if isinstance(字段,(dict,list,str,bytes,bytearray)):
        return 字段
    取值=getattr(字段,'get',None)
    if callable(取值):
        return 取值()
    return 字段

def 是易失(字段:object)->bool:
    '配置单元格在写入后还能变'
    if isinstance(字段,(dict,list,str,bytes,bytearray,int,float,bool,type(None))):
        return False
    return callable(getattr(字段,'get',None))

def 收许可(待验:object)->object:
    'allowedApps 可以是活开关单元格，也可以是静态列表；列表条目收成冻结值'
    if 是易失(待验):
        return 待验
    if not isinstance(待验,list):
        raise ValueError('allowedApps 必须是数组')
    许可快照=[]
    for 许可项 in 待验:
        if not isinstance(许可项,dict):
            raise ValueError('allowedApps 的条目必须是对象')
        标识=许可项.get('id')
        if not isinstance(标识,str) or 摘要64.fullmatch(标识) is None:
            raise ValueError('allowedApps 的 id 必须是 64 位小写十六进制')
        名称=许可项.get('name')
        if not isinstance(名称,str):
            raise ValueError('allowedApps 的 name 必须是字符串')
        路径=许可项.get('executablePath')
        if not isinstance(路径,str) or len(路径)<1:
            raise ValueError('allowedApps 的 executablePath 必须是非空字符串')
        许可快照.append(应用程序许可(标识,名称,路径))
    return tuple(许可快照)


class 计算机操作配置(BaseModel):
    '原生可执行文件与单次操作的资源上限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    允许的应用程序:object=Field(default_factory=tuple,alias='allowedApps',description='允许的应用程序，活开关单元格或列表')
    辅助路径:str|None=Field(None,alias='helperPath',description='原生辅助程序路径，省略则准备包内可执行文件')
    构建超时毫秒:int=Field(300000,alias='buildTimeoutMs',ge=1,le=整数上限,description='准备原生程序的时限')
    超时毫秒:int=Field(30000,alias='timeoutMs',ge=1,le=整数上限,description='一次原生请求的时限')
    连接超时毫秒:int=Field(5000,alias='connectTimeoutMs',ge=1,le=整数上限,description='建立原生连接的时限')
    截图超时毫秒:int=Field(5000,alias='screenshotTimeoutMs',ge=1,le=整数上限,description='一次截图的时限')
    辅助功能超时毫秒:int=Field(3000,alias='axTimeoutMs',ge=1,le=整数上限,description='一次辅助功能读取的时限')
    最大响应字节:int=Field(32*1024*1024,alias='maxResponseBytes',ge=1024,description='原生响应的字节上限')
    最大应用程序匹配数:int=Field(20,alias='maxAppMatches',ge=1,le=1000,description='findApps 最多交回几个')
    最大剪贴板字节:int=Field(32*1024*1024,alias='maxClipboardBytes',ge=1024,description='粘贴读回的剪贴板字节上限')
    粘贴读取超时毫秒:int=Field(1000,alias='pasteReadTimeoutMs',ge=1,le=整数上限,description='粘贴前读剪贴板的时限')
    最大请求字节:int=Field(1024*1024,alias='maxRequestBytes',ge=1024,description='原生请求的字节上限')
    拖拽时长毫秒:int=Field(400,alias='dragDurationMs',ge=1,le=5000,description='一次拖拽的时长')
    拖拽步数:int=Field(20,alias='dragSteps',ge=1,le=240,description='一次拖拽拆成几步')
    文本事件间隔毫秒:float=Field(0.25,alias='textEventIntervalMs',ge=0,le=1000,description='逐个文本事件之间隔多久')
    宽限毫秒:int=Field(3000,alias='graceMs',ge=1,le=整数上限,description='关标准输入后留给辅助进程的时间')
    最大元素数:int=Field(2000,alias='maxElements',ge=1,le=10000,description='一次观察最多带几个元素')
    最大深度:int=Field(25,alias='maxDepth',ge=1,le=100,description='一次观察最多走多深')

    @field_validator('允许的应用程序',mode='before')
    @classmethod
    def 核对允许的应用程序(类,待验:object)->object:
        '活开关原样留着，静态列表在加载期收成冻结值'
        return 收许可(待验)

class 计算机操作后端:
    '平台准备好的可执行文件、传输和操作说明'

    def __init__(自身,辅助路径:str,创建通道:可调用,指引:str,描述:str):
        '记下这一平台的四件东西'
        自身.辅助路径=辅助路径
        自身.创建通道=创建通道
        自身.指引=指引
        自身.描述=描述

def 当前授予(配置:计算机操作配置)->list:
    '把易失单元格读成授予列表'
    结果=[]
    明文=读取易失(配置.允许的应用程序)
    if 是易失(配置.允许的应用程序):
        for 授予项 in 明文:
            结果.append(应用程序许可.从原始(授予项))
        return 结果
    for 授予项 in 明文:
        结果.append(授予项)
    return 结果

def 渲染结果(参数:object,原生值:object)->list:
    '原生值留给程序。进模型内容的只有元数据和已存储的图像'
    if not isinstance(参数,dict) or 参数.get('method')!='screenshot':
        return [{'type':'text','text':紧凑json编码(原生值)}]
    元数据={}
    for 字段名,字段值 in 原生值.items():
        if 字段名 not in ('data','mimeType','attachment'):
            元数据[字段名]=字段值
    return [{'type':'text','text':紧凑json编码(元数据)},{'type':'image','attachment':原生值['attachment']}]

def _请求违规(值:object)->tuple:
    '模型操作不合声明时交回可读的违规说明'
    成功,_数据,问题列表=操作参数.尝试请求(值)
    if 成功:
        return ()
    return (校验基元.请求问题消息(问题列表) or '请求无效',)

def 截图存储(上下文:上下文,执行:调用范围)->tuple:
    '请求截图之前先解析调用模型和附件存储'
    附件:附件插件|None=上下文.获取服务('attachments',False)
    if 附件 is None:
        raise 工具上下文不可用错误('CUA 截图需要附件存储')
    智能体=执行.智能体
    会话头=智能体.session.请求头()
    路由=会话头.get('config') if isinstance(会话头,dict) else None
    提供方=路由.get('provider') if isinstance(路由,dict) else None
    模型=路由.get('model') if isinstance(路由,dict) else None
    选项=智能体.options if isinstance(getattr(智能体,'options',None),dict) else {}
    if 提供方 is None:
        提供方=选项.get('provider')
    if 模型 is None:
        模型=选项.get('model')
    语言模型:语言模型运行时|None=上下文.获取服务('llm',False)
    if 提供方 is None or 模型 is None or 语言模型 is None:
        raise 工具上下文不可用错误('无法解析 CUA 截图的模型路由')
    信息=语言模型.解析模型信息(提供方,模型)
    模态=None if 信息 is None else 信息.输入模态
    if 模态 is None or 'image' not in 模态:
        raise 原生错误('CUA 截图要求模型 "'+str(模型)+'" 声明图像输入')
    def 目标(图像:dict)->object:
        '这一模型和这一张图的请求目标'
        return 语言模型.图像请求目标(提供方,模型,图像)
    return 附件,目标

def 文件网址(路径:str)->str:
    '本地文件的 file URL，不放进错误消息'
    绝对=os.path.abspath(路径).replace('\\','/')
    if 绝对.startswith('/'):
        return 'file://'+绝对
    return 'file:///'+绝对#盘符前要多一个斜杠

def 安装计算机操作(上下文:上下文,配置:计算机操作配置,后端:计算机操作后端):
    '按配置和后端挂载工具与对象运行时'
    # 握手限额从已校验配置抄出，不在这里再解释缺省
    原生配置=原生运行配置(
        后端.辅助路径,os.getcwd(),配置.超时毫秒,配置.辅助功能超时毫秒,
        配置.连接超时毫秒,配置.截图超时毫秒,配置.最大请求字节,配置.最大响应字节,
        配置.宽限毫秒,配置.文本事件间隔毫秒,
    )
    纤程=getattr(上下文,'纤程',None)
    插件配置=None if 纤程 is None else getattr(纤程,'插件配置',None)
    条目选项=None if 插件配置 is None else getattr(插件配置,'选项',None)
    条目标识=条目选项.get('id') if isinstance(条目选项,dict) else None
    def 关闭设置自动(设置上下文:上下文):
        '这一纤程关闭 settings 自动写入'
        def 挂配置()->可调用:
            'auto 为假，修订由这次同意自己带'
            return 设置上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
        设置上下文.副作用(挂配置)
    上下文.依赖启动(['settings'],关闭设置自动)
    def 获取写入器()->可调用|None:
        '有设置条目才返回写入器'
        设置:设置提供方|None=上下文.获取服务('settings',False)
        if 条目标识 is None or 设置 is None:
            return None
        描述符=None
        for 条目 in 设置.描述命名空间(True):
            if 条目.命名空间==条目标识:
                描述符=条目
                break
        if 描述符 is None:
            return None
        def 写入(授予列表:list):
            '整段替换 allowedApps'
            写出=[]
            for 一项 in 授予列表:
                写出.append(一项.转字典())
            return 设置.按路径改写(条目标识,[{'op':'set','path':['allowedApps'],'value':写出}],描述符.修订)
        return 写入
    def 授予()->list:
        '每次读取当前允许的应用程序'
        return 当前授予(配置)
    访问=应用程序访问(上下文,访问选项(授予,获取写入器))
    客户端表={}
    进行中={}
    所有者清理={}
    已关闭标记键='计算机操作.已关闭智能体'#智能体内部数据上的关闭标记，布尔，不指回智能体
    def 建立所有者(智能体:object)->操作所有者:
        '每个智能体一条连接和一份坐标'
        # 已拆除的智能体不能再开连接；已有清理记录则复用
        if 获取内部数据(智能体,已关闭标记键,False) is True or 上下文.agents.获取(智能体.id) is not 智能体:
            raise 工具上下文不可用错误('dsh-cua 智能体已被拆除')
        键=id(智能体)
        现有=所有者清理.get(键)
        if 现有 is not None:
            return 现有
        状态={'开始':False,'完成':threading.Event()}
        关闭锁=threading.Lock()
        def 关闭():
            '关掉客户端并忘掉这个任务的同意'
            # 只有第一次进入的人释放连接，后来的调用等到结束
            with 关闭锁:
                if 状态['开始']:
                    等=True
                else:
                    状态['开始']=True
                    等=False
            if 等:
                状态['完成'].wait()
                return
            设置内部数据(智能体,已关闭标记键,True)
            try:
                客户端=客户端表.get(键)
                if 客户端 is not None:
                    客户端.释放()
            finally:
                for 完成,所有者智能体 in list(进行中.items()):
                    if 所有者智能体 is 智能体:
                        完成.wait()
                客户端表.pop(键,None)
                访问.忘记(智能体)
                所有者清理.pop(键,None)
                状态['完成'].set()
        def 挂关闭()->可调用:
            '智能体纤程拆除时关闭'
            return 关闭
        释放器=智能体.ctx.副作用(挂关闭,'dsh-cua.agent')
        所有者=操作所有者(关闭,释放器,计算机操作坐标())
        所有者清理[键]=所有者
        return 所有者
    def 调用原生(请求值:dict,执行:调用范围)->object:
        '加上宿主资源字段，截图和选择应用程序走各自的路径'
        # 模型参数先换算坐标，再按方法补上宿主限额
        方法=请求值['method']
        模型参数=请求值['params']
        参数=dict(执行.坐标.参数(请求值))
        智能体=执行.智能体
        客户端=执行.原生客户端
        if 方法=='findApps':
            参数['maxAppMatches']=配置.最大应用程序匹配数
        elif 方法=='paste':
            参数['maxClipboardBytes']=配置.最大剪贴板字节
            参数['pasteReadTimeoutMs']=配置.粘贴读取超时毫秒
            参数['maxElements']=配置.最大元素数
            参数['maxDepth']=配置.最大深度
        elif 方法=='getState':
            参数['maxElements']=配置.最大元素数
            参数['maxDepth']=配置.最大深度
        elif 方法=='drag':
            参数['durationMs']=配置.拖拽时长毫秒
            参数['steps']=配置.拖拽步数
        def 请求原生()->object:
            '发一帧'
            return 客户端.请求(方法,参数,执行.调用号)
        # 截图先入库再编码；缩小过才用规范化前的尺寸对照原图
        if 方法=='screenshot':
            附件,目标=截图存储(上下文,执行)
            截图=原生截图结果(请求原生())
            引用列表=准入编码图像批次(附件,[{'data':截图['data'],'mediaType':截图['mimeType']}])
            引用=引用列表[0]
            if 引用.原始宽 is not None:
                对照宽=引用.原始宽
                对照高=引用.原始高
            else:
                对照宽=引用.宽度
                对照高=引用.高度
            if 对照宽!=截图['pixelWidth'] or 对照高!=截图['pixelHeight']:
                raise 原生错误('原生截图的尺寸与解码后的图像不一致')
            引用字典=引用.组字典()
            图像:请求图像附件=附件.读取图像请求(引用字典,目标(引用字典))
            执行.坐标.截图(模型参数['appHandle'],截图['windowId'],截图['bounds'],{'width':图像.宽度,'height':图像.高度})
            数据=图像.数据
            if isinstance(数据,str):
                编码=数据
            else:
                编码=base64.b64encode(bytes(数据)).decode('ascii')
            返回=dict(截图)
            返回['mimeType']=图像.媒体类型
            返回['data']=编码
            返回['pixelWidth']=图像.宽度
            返回['pixelHeight']=图像.高度
            返回['coordinateSpace']='screenshot-pixels'
            返回['attachment']=引用字典
            return 返回
        # 剪贴板跨进程只有一个写者；getApp 在同意之后才启动
        if 方法=='paste':
            def 持锁()->object:
                '锁内再发一次'
                return 请求原生()
            结果=写锁工具.带文件锁(os.path.join(tempfile.gettempdir(),'dsh-cua-system-clipboard'),持锁,{'waitMs':配置.超时毫秒})
        else:
            结果=请求原生()
        if 方法=='getApp':
            准备结果=应用程序结果(结果,True)#pid 可以先空着
            授权=授权结果(结果)
            访问.选择(智能体,客户端,准备结果['appHandle'],授权,None)
            if 准备结果.get('pid') is None:
                def 启动(_寿命:object)->object:
                    '同意之后才启动'
                    return 客户端.请求('launchApp',{'appHandle':准备结果['appHandle']},执行.调用号)
                选中应用程序=应用程序结果(访问.运行(客户端,准备结果['appHandle'],None,启动))
            else:
                选中应用程序=应用程序结果(准备结果)
            if 选中应用程序['appHandle']!=准备结果['appHandle']:
                raise 原生错误('启动后的应用程序换成了另一个句柄')
            return 选中应用程序
        if 方法=='getCapabilities':#能力结果是开放对象，再写上坐标空间
            if not isinstance(结果,dict):
                raise 协议错误('能力数据无效')
            能力=dict(结果)
            能力['coordinateSpace']='screenshot-pixels'
            #旧版 helper 不报这三项。systemInput 缺省为假，键盘作用域缺省为空，
            #辅助功能能力缺省按平台声明推断，绝不当成支持
            if 'systemInput' not in 能力:
                能力['systemInput']=False
            if 'keyboard' not in 能力:
                能力['keyboard']=[]
            if 'appLevelAccessibility' not in 能力:
                能力['appLevelAccessibility']=False
            return 能力
        if 方法=='getState':
            状态=状态结果(结果)
            if 状态.get('windowId') is None:
                执行.坐标.观察(状态['appHandle'],状态['windows'])
            else:
                执行.坐标.观察(状态['appHandle'],状态['windows'],状态['windowId'])
            return 状态
        if 方法=='listWindows':
            执行.坐标.观察(模型参数['appHandle'],窗口结果(结果))
        return 结果
    def 运行时():
        '登记提供方、工具和提示，拆除时清掉连接'
        yield 上下文.computerUse.登记(计算机操作提供方名('dsh-cua'))
        def 清理():
            '等已接受的工作和连接都结束'
            # 先取消同意等待，再关连接，最后摘掉智能体上的副作用
            错误=[]
            try:
                访问.释放()
            except Exception as 清理异常:
                错误.append(清理异常)
            for 完成 in list(进行中):
                完成.wait()
            所有者们=list(所有者清理.values())
            for 所有者 in 所有者们:
                try:
                    所有者.关闭()
                except Exception as 失败:
                    错误.append(失败)
            for 所有者 in 所有者们:
                try:
                    所有者.释放()
                except Exception as 失败:
                    错误.append(失败)
            if len(错误)>0:
                raise 聚合错误(错误,'dsh-cua 辅助进程清理失败')
        yield 清理
        def 执行(参数:object,执行元数据:工具执行)->object:
            '校验操作，保证这个智能体有连接，然后派发'
            # 死连接先清掉；带句柄的操作必须已经选过应用程序
            请求值=请求(参数)
            智能体=执行元数据.智能体
            if 智能体 is None:
                raise 工具上下文不可用错误('dsh-cua 需要由智能体拥有的执行')
            所有者=建立所有者(智能体)
            完成=threading.Event()
            进行中[完成]=智能体
            try:
                先前=客户端表.get(id(智能体))
                if 先前 is not None and 先前.已释放:
                    先前.释放()
                客户端=客户端表.get(id(智能体))
                有句柄='appHandle' in 请求值['params']
                if 有句柄 and 客户端 is None:
                    raise 原生错误('读取或控制之前，请先用 getApp 选择应用程序')
                if 客户端 is None or (客户端.已释放 and not 有句柄):
                    def 报告(消息:str):
                        '诊断进宿主日志'
                        上下文.日志.调试(消息)
                    客户端=原生客户端(上下文,原生配置,后端.创建通道,报告)
                    客户端表[id(智能体)]=客户端
                    所有者=替换(所有者,坐标=计算机操作坐标())#新连接没有旧截图
                    所有者清理[id(智能体)]=所有者
                def 派发(_寿命:object)->object:
                    '带上坐标再派发'
                    范围=调用范围(智能体,执行元数据.调用号,客户端,所有者.坐标)#本包自己的调用范围，不是工具执行
                    return 调用原生(请求值,范围)
                if 有句柄:
                    return 访问.运行(客户端,请求值['params']['appHandle'],None,派发)
                return 派发(None)
            finally:
                完成.set()
                进行中.pop(完成,None)
        yield 上下文.tools.登记定义(构造外部定义(
            'cua',
            后端.描述,
            执行,
            外部声明(
                参数模式=请求模式,
                校验参数=_请求违规,
                校验输出=lambda 值: (),
            ),
            渲染=渲染结果,
        ))
        def 提示文本(_上下文:object=None)->str:
            '持久 REPL 才附上对象接口的初始化片段'
            运行时=上下文.获取服务('ptcRuntime',False)
            格式=None if 运行时 is None else getattr(运行时,'programFormat',None)
            if 格式!='repl':
                return 后端.指引
            网址=文件网址(os.path.join(os.path.dirname(os.path.abspath(__file__)),'桥接.py'))
            return 后端.指引+'\n\nPersistent PTC initialization:\nvar { connectCua } = await import('+json.dumps(网址)+');\nvar cua = connectCua(() => tools.cua, text => console.log(text));'
        yield 上下文.systemPrompt.段落(
            'computer-use:dsh-cua',
            上下文.systemPrompt.获取段落顺序('TOOL_COMPUTER_USE'),
            提示文本,
        )
    上下文.副作用(运行时,'dsh-cua.runtime')
