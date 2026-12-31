from __future__ import annotations
lazy import os,sys,threading,uuid
lazy import tempfile,shutil
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 上下文 as 新建上下文
lazy from ...依赖.工具 import 二进制
lazy from ...文件系统.文件系统 import (
    文件过大,解析选项,文件系统目标,仅新建意图,按版本替换意图,编辑请求,编辑守卫,字节窗口,
)
lazy from ...文件系统.文件系统沙盒 import 沙箱文件系统
lazy from ...子进程.子进程 import 可执行未找到错误,进程环境
lazy from ...子进程.本地子进程 import 本地子进程运行时
lazy from ...沙盒.本地沙盒 import 本地沙箱提供方
lazy from ...沙盒.沙盒策略 import 沙箱政策插件,沙箱政策
lazy from ...会话.会话投影 import 会话投影注册表
lazy from ...基础设施.通用工具 import 摘要十六进制
lazy from ...基础设施.通用工具 import 路径转正斜杠
lazy from .异常 import ssh错误,远端可执行文件未找到
lazy from .协议 import ssh请求对等,ssh进程句柄上限,ssh文本流上限,ssh协议版本
lazy from .流安全 import 一次性门
lazy from .远端进程 import 远端进程
lazy from .模式 import (
    编辑模式,
    环境模式,
    意图模式,
    政策模式,
    线模式工具,
)

__all__=['运行ssh辅助']

最大帧字节=64*1024*1024
最大文本字节=8*1024*1024

def 空对象(待验:object)->dict:
    '空对象'
    if not isinstance(待验,dict) or len(待验)>0:
        raise ssh错误('需要空对象')
    return 待验

@数据类(frozen=True)
class 标识请求:
    '校验过后的进程或文本流标识'
    标识:object

@数据类(frozen=True)
class 服务装配:
    '助手进程里挂上的上下文，和逆序拆除'
    上下文:object
    关闭:object

@数据类(frozen=True)
class 文本流登记:
    '一条还没读完的文本流迭代器'
    迭代器:object

def 进程标识请求(待验:object)->标识请求:
    '只含 id'
    if not isinstance(待验,dict) or 'id' not in 待验:
        raise ssh错误('需要进程 id')
    return 标识请求(线模式工具.进程标识模式(待验['id']))

def 文本流标识请求(待验:object)->标识请求:
    '只含流 id'
    if not isinstance(待验,dict) or 'id' not in 待验:
        raise ssh错误('需要文本流 id')
    return 标识请求(线模式工具.文本流标识模式(待验['id']))

def 装服务()->服务装配:
    '挂投影、政策、沙箱 fs、本地进程与本地沙箱'
    上下文=新建上下文()
    纤程表=[]
    def 挂(插件:object,配置:object=None):
        '启动插件并记下纤程'
        纤程=上下文.启动插件(插件,配置)
        纤程.等待()
        纤程表.append(纤程)
    挂(会话投影注册表)
    挂(沙箱政策插件,{'mode':'read-only','workspaceRoot':os.getcwd()})
    挂(沙箱文件系统,{'cwd':os.getcwd()})
    挂(本地子进程运行时)
    挂(本地沙箱提供方)
    def 关闭():
        '逆序拆除纤程'
        for 纤程 in reversed(纤程表):
            if 纤程.拆除 is not None:
                纤程.拆除()
    return 服务装配(上下文,关闭)

def 运行ssh辅助(传输:dict):
    '传输含 input/output/entryPath。调用线程等到通道关闭且清理完成；非 POSIX、装服务失败或清理失败则抛出'
    #非 POSIX 直接拒绝，然后装本地服务和进程表
    平台=sys.platform
    if 平台!='linux' and not 平台.startswith('linux') and 平台!='darwin':
        raise ssh错误('SSH 助手需要 POSIX 宿主')
    运行时=装服务()
    上下文=运行时.上下文
    临时根=tempfile.mkdtemp(prefix='dsh-ssh-',dir='/tmp')
    进程表=远端进程(上下文,临时根,ssh进程句柄上限,30000)
    迭代器表={}
    已握手=False
    工作区=os.getcwd()
    清理门=一次性门()

    def 关闭():
        '等进程自己结束、拆服务。没有残留预留时再删根。重复调用等到同一次清理结束'
        清理门.执行(清理一次)

    def 清理一次():
        '真正做一次清理：等进程、拆服务、删根'
        迭代器表.clear()#只摘登记，不关还在读的迭代器
        进程关闭错误=None
        try:
            进程表.关闭()
        except Exception as 错误:#进程表失败之后仍要拆服务
            进程关闭错误=错误
        try:
            try:
                运行时.关闭()
            finally:#没有残留预留才删根
                if len(进程表.记录)==0:
                    shutil.rmtree(临时根,ignore_errors=True)
        finally:
            if 进程关闭错误 is not None:
                raise 进程关闭错误

    def 解析政策(原始:object)->沙箱政策:
        '规范化 workspaceRoot，并收成助手本地沙箱文件系统认的沙箱政策对象'
        解析结果=政策模式(原始)
        目标=上下文.fs.解析(解析结果.工作区根)
        附加=None if 解析结果.附加可写根 is None else list(解析结果.附加可写根)
        return 沙箱政策(
            解析结果.模式,
            上下文.fs.进程路径(目标),
            附加,
            解析结果.会话号,
        )

    def 作目标(原始:object)->文件系统目标:
        '校验目标'
        目标=线模式工具.目标模式(原始)
        return 文件系统目标(目标.目标键,目标.展示路径)

    def 处理方法(方法:str,原始:object)->object:
        'hello 之后的私有操作。成功返回结果，失败抛出'
        nonlocal 工作区,已握手
        #hello 只接受一次，并记下工作区
        if 方法=='hello':
            if 已握手:
                raise ssh错误('SSH 助手握手已经完成')
            if not isinstance(原始,dict):
                raise ssh错误('需要 hello 对象')
            if 原始.get('protocol')!=ssh协议版本:
                raise ssh错误('需要协议 '+str(ssh协议版本))
            工作区路径=线模式工具.远端路径(原始.get('workspace'))
            租期毫秒=原始.get('leaseMs')
            if isinstance(租期毫秒,bool) or not isinstance(租期毫秒,int) or 租期毫秒<3000 or 租期毫秒>600000:
                raise ssh错误('需要 leaseMs')
            引导=原始.get('bootstrapPath')
            种类=传输.get('kind','script')
            if 种类=='executable' and 引导 is not None:#可执行文件自带引导，不能再给路径
                raise ssh错误('可执行的 SSH 助手使用其内嵌的 PTC 引导')
            if 引导 is not None:
                线模式工具.远端路径(引导)
            工作区=上下文.fs.进程路径(上下文.fs.解析(工作区路径))
            已握手=True
            入口字节=open(传输['entryPath'],'rb').read()
            可执行=sys.executable
            结果={
                'protocol':ssh协议版本,
                'hash':摘要十六进制(入口字节),
                'kind':种类,
                'platform':'linux' if 平台=='linux' or 平台.startswith('linux') else 'darwin',
                'interpreterVersion':sys.version.split()[0],
                'executable':路径转正斜杠(可执行) if not 可执行.startswith('/') else 可执行,
                'root':临时根,
                'workspace':工作区,
            }
            if 引导 is not None:
                结果['bootstrapHash']=摘要十六进制(open(引导,'rb').read())
            return 结果
        if not 已握手:
            raise ssh错误('SSH 助手当前不接受操作')
        #进程、终端和可执行文件转给进程表
        if 方法=='heartbeat':
            空对象(原始)
            return None
        if 方法=='close':
            空对象(原始)
            return 关闭()
        if 方法=='process.prepare':
            return 进程表.准备(原始)
        if 方法=='process.start':
            return 进程表.启动(进程标识请求(原始).标识)
        if 方法=='process.done':
            return 进程表.完成(进程标识请求(原始).标识)
        if 方法=='process.wait':
            return 进程表.等待(进程标识请求(原始).标识)
        if 方法=='process.terminate':
            return 进程表.终止(进程标识请求(原始).标识)
        if 方法=='terminal.environment':
            空对象(原始)
            return 上下文.subprocess.终端环境().转字典()
        if 方法=='terminal.resize':
            if not isinstance(原始,dict):
                raise ssh错误('需要调整大小对象')
            return 进程表.调整终端尺寸(线模式工具.进程标识模式(原始.get('id')),原始['cols'],原始['rows'])
        if 方法=='terminal.write' or 方法=='terminal.inspect' or 方法=='terminal.activity' or 方法=='terminal.signal':
            if not isinstance(原始,dict):
                raise ssh错误('需要终端对象')
            if 方法=='terminal.write':
                操作='write'
            elif 方法=='terminal.inspect':
                操作='inspect'
            elif 方法=='terminal.activity':
                操作='activity'
            else:
                操作='signal'
            return 进程表.终端操作(线模式工具.进程标识模式(原始.get('id')),操作,原始.get('value'))
        if 方法=='executable':
            if not isinstance(原始,dict) or 'command' not in 原始:
                raise ssh错误('需要 command')
            环境=None if 'env' not in 原始 else 进程环境.从原始({环境键:环境值 for 环境键,环境值 in 环境模式(原始['env']).items() if 环境值 is not None})#丢掉值为空的墓碑
            try:
                return 上下文.subprocess.解析可执行文件(原始['command'],环境)
            except 可执行未找到错误 as 错误:
                raise 远端可执行文件未找到(str(错误)) from 错误
        if 方法=='sandbox':
            if not isinstance(原始,dict):
                raise ssh错误('需要沙箱对象')
            政策=解析政策(原始['policy'])
            if 政策.模式=='danger-full-access':#这种模式不用再包一层
                raise ssh错误('未隔离的 argv 不需要沙箱包装')
            return 上下文.sandbox.隔离(原始['argv'],政策)
        #文件操作走沙箱文件系统；整文有字节上限
        if 方法=='fs.resolve' or 方法=='fs.lstat':
            if not isinstance(原始,dict):
                raise ssh错误('需要路径对象')
            工作目录=原始['cwd'] if 'cwd' in 原始 and 原始['cwd'] is not None else 工作区
            选项=解析选项(工作目录)
            if 方法=='fs.resolve':
                return 上下文.fs.解析(原始['path'],选项).转字典()
            信息=上下文.fs.链接状态(原始['path'],选项)
            return None if 信息 is None else 信息.转字典()
        if 方法=='fs.stat' or 方法=='fs.list' or 方法=='fs.readText' or 方法=='fs.stream':
            目标=作目标(原始['target'] if isinstance(原始,dict) and 'target' in 原始 else 原始)
            if 方法=='fs.stat':
                信息=上下文.fs.状态(目标)
                return None if 信息 is None else 信息.转字典()
            if 方法=='fs.list':
                return [条目.转字典() for 条目 in 上下文.fs.列目录(目标)]
            if 方法=='fs.stream':
                if len(迭代器表)>=ssh文本流上限:
                    raise ssh错误('SSH 文本流已达上限')
                文本流=上下文.fs.流文本(目标)
                迭代器=iter(文本流)
                try:
                    if len(迭代器表)>=ssh文本流上限:
                        raise ssh错误('SSH 文本流已达上限')
                    标识=str(uuid.uuid4())
                    迭代器表[标识]=文本流登记(迭代器)
                    return 标识
                except BaseException as 错误:
                    raise 错误
            文本流=上下文.fs.流文本(目标)
            文本=''
            字节=0
            for 数据块 in 文本流:
                字节+=len(数据块.encode('utf-8'))
                if 字节>最大文本字节:
                    raise 文件过大('SSH 整文传输超出有界帧预算；请改用流式传输')
                文本+=数据块
            return 文本
        if 方法=='fs.next' or 方法=='fs.streamClose':
            标识=文本流标识请求(原始).标识
            if 标识 not in 迭代器表:
                raise ssh错误('未知的 SSH 文本流')
            记录=迭代器表[标识]
            if 方法=='fs.streamClose':
                del 迭代器表[标识]
                return None#登记摘了，迭代器还可以继续读完
            try:
                下一块文本=next(记录.迭代器)
                return {'done':False,'value':下一块文本}
            except StopIteration:
                del 迭代器表[标识]
                return {'done':True,'value':''}
            except BaseException as 错误:
                if 标识 in 迭代器表:
                    del 迭代器表[标识]
                raise 错误
        if 方法=='fs.readBytes' or 方法=='fs.readRange':
            if not isinstance(原始,dict):
                raise ssh错误('需要字节请求')
            目标=作目标(原始['target'])
            if 方法=='fs.readBytes':
                上限=原始.get('maxBytes')
                if isinstance(上限,bool) or not isinstance(上限,int) or 上限<0:
                    raise ssh错误('需要非负的 maxBytes')
                字节=上下文.fs.读取字节(目标,min(上限,最大文本字节))
            else:
                偏移=原始.get('offset')
                长度=原始.get('length')
                if isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0:
                    raise ssh错误('需要非负的 offset')
                if isinstance(长度,bool) or not isinstance(长度,int) or 长度<0 or 长度>最大文本字节:
                    raise ssh错误('需要 length')
                字节=上下文.fs.读取字节范围(目标,字节窗口(偏移,长度))
            return 二进制.转base64(字节 if isinstance(字节,bytes) else bytes(字节))
        if 方法=='fs.write' or 方法=='fs.edit':
            if not isinstance(原始,dict):
                raise ssh错误('需要变更')
            目标=作目标(原始['target'])
            解析结果=解析政策(原始['policy'])
            if 方法=='fs.write':
                内容=原始.get('content')
                if not isinstance(内容,str):
                    raise ssh错误('需要内容字符串')
                期望=None
                if 'expected' in 原始:
                    意图=意图模式(原始['expected'])
                    if 意图.种类=='createIfAbsent':
                        期望=仅新建意图()
                    else:
                        期望=按版本替换意图(意图.版本)
                return 上下文.fs.写文本(目标,内容,期望,沙箱政策=解析结果).转字典()
            编辑=编辑请求.从原始(编辑模式(原始.get('edit')).转字典())
            期望=None
            if 'expected' in 原始 and 原始['expected'] is not None:
                期望对象=原始['expected']
                if not isinstance(期望对象,dict) or set(期望对象.keys())!={'version'} or not isinstance(期望对象.get('version'),str):#只能有一个 version 字符串
                    raise ssh错误('需要版本字符串')
                期望=编辑守卫(期望对象['version'])
            return 上下文.fs.编辑文本(目标,编辑,期望,沙箱政策=解析结果).转字典()
        raise ssh错误('未知的 SSH 助手操作：'+方法)

    #对等关掉之后，清理错误才回到这条调用线程
    对等=ssh请求对等(传输['input'],传输['output'],最大帧字节,128,处理方法)
    通道门=threading.Event()
    通道错误=None
    def 对等已关(错误:object=None):
        '在读线程里做完清理，再唤醒调用线程'
        nonlocal 通道错误
        try:
            关闭()
        except Exception as 清理失败:#留给调用线程抛
            通道错误=清理失败
        finally:
            通道门.set()
    对等.关闭回调.append(对等已关)
    通道门.wait()
    if 通道错误 is not None:
        raise 通道错误
