'Windows 作业运行器的私有文件协议：启动请求、结果与终止标记。父侧与运行器共用，形状对齐上游 runner-protocol'
from __future__ import annotations
lazy import errno,json,os
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...存储.临时目录 import 临时目录工具
lazy from .异常 import 本地子进程错误
lazy from .Linux范围 import Linux范围工具

__all__=(
    '创建启动文件','启动文件从定位','消费启动请求','读取运行结果','发布运行结果',
    '运行器协议工具','归整派生错误',
)

请求文件名='run-request.json'#父侧写给运行器的一次性启动请求
结果文件名='run-result.json'#运行器写回的唯一结局
终止标记名='terminate'#父侧请求终止目标树时留下的空标记
#上游按 Win32 错误码给 spawn 失败定名；这里保留同一张表
派生错误码表={2:'ENOENT',3:'ENOENT',267:'ENOENT',5:'EPERM',193:'EFTYPE',740:'EACCES'}

def 创建启动文件(请求:dict)->dict:
    '创建私有目录与一份完整启动请求，交回本 spawn 的四条私有路径'
    目录=临时目录工具.开临时目录('subprocess-launch')
    文件={
        'directory':目录,
        'requestPath':os.path.join(目录,请求文件名),
        'resultPath':os.path.join(目录,结果文件名),
        'terminatePath':os.path.join(目录,终止标记名),
    }
    try:
        描述符=os.open(文件['requestPath'],os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        try:
            os.write(描述符,紧凑json编码(请求).encode('utf-8'))
        finally:
            os.close(描述符)
        return 文件
    except BaseException:
        运行器协议工具.清理启动文件(文件)
        raise

def 启动文件从定位(定位:str)->dict:
    '从绝对请求路径推导本 spawn 的私有路径。只认 run-request.json'
    if not os.path.isabs(定位) or os.path.basename(定位)!=请求文件名:
        raise 本地子进程错误('subprocess-local：Windows 运行器收到了无效的启动请求定位')
    目录=os.path.dirname(定位)
    return {
        'directory':目录,
        'requestPath':定位,
        'resultPath':os.path.join(目录,结果文件名),
        'terminatePath':os.path.join(目录,终止标记名),
    }

def 消费启动请求(路径:str)->dict:
    '严格读并删掉一次性启动请求。只收 type=start 的 cwd 与字符串环境表'
    with open(路径,'r',encoding='utf-8') as 句柄:
        原文=句柄.read()
    os.unlink(路径)
    待验=json.loads(原文)
    if (not Linux范围工具.是否记录(待验) or not Linux范围工具.键集精确(待验,['type','cwd','env']) or 待验['type']!='start'
            or not isinstance(待验['cwd'],str) or not isinstance(待验['env'],dict)):
        raise 本地子进程错误('subprocess-local：Windows 运行器收到了无效的启动请求')
    for 环境键,环境值 in 待验['env'].items():
        if not isinstance(环境键,str) or not isinstance(环境值,str):
            raise 本地子进程错误('subprocess-local：Windows 运行器收到的启动请求环境表不是字符串表')
    return {'cwd':待验['cwd'],'env':dict(待验['env'])}

def 发布运行结果(结果路径:str, 结果:dict):
    '把唯一一条结局写成独占的新文件。写不进去由调用方按基础设施失败收尾'
    with open(结果路径,'x',encoding='utf-8') as 句柄:
        句柄.write(紧凑json编码(结果))

def 读取运行结果(路径:str)->dict|None:
    '严格读结局记录。不存在为 None；畸形或未知分支抛错'
    if not os.path.exists(路径):
        return None
    with open(路径,'r',encoding='utf-8') as 句柄:
        待验=json.loads(句柄.read())
    if not Linux范围工具.是否记录(待验) or not isinstance(待验['type'] if 'type' in 待验 else None,str):
        raise 本地子进程错误('subprocess-local：Windows 运行器交回了无效的结果')
    if 待验['type']=='error':
        return Linux范围工具.解析错误结果(待验)
    if 待验['type']=='target-exit':
        退出码=待验['exitCode'] if 'exitCode' in 待验 else None
        if (not Linux范围工具.键集精确(待验,['type','exitCode']) or type(退出码) is not int
                or 退出码<0 or 退出码>0xFFFFFFFF):
            raise 本地子进程错误('subprocess-local：Windows 运行器交回了无效的 target-exit 结果')
        return {'type':'target-exit','exitCode':退出码}
    raise 本地子进程错误('subprocess-local：Windows 运行器交回了未知结果：'+待验['type'])

class 运行器协议工具:
    'Windows 作业运行器私有文件协议里被多处使用的收尾与错误记录'

    @staticmethod
    def 清理启动文件(文件:dict):
        '仅尽力移除为本 spawn 创建的私有路径'
        try:
            for 路径 in (文件['requestPath'],文件['resultPath'],文件['terminatePath']):
                try:
                    os.unlink(路径)
                except OSError as 错误:
                    if 错误.errno!=errno.ENOENT:
                        raise 错误
            os.rmdir(文件['directory'])
        except OSError:
            return#崩溃残渣保持私有

    @staticmethod
    def 序列化运行器错误(错误:object)->dict:
        '把任意抛出值收成有界的跨进程错误记录：name/message 与可选 code/syscall/path'
        源=错误 if isinstance(错误,BaseException) else RuntimeError(str(错误))
        名称=type(源).__name__
        记录={'name':名称 if 名称!='' else 'Error','message':str(源)}
        错误号=getattr(源,'errno',None)
        if isinstance(错误号,int):
            码名=errno.errorcode.get(错误号)
            if 码名 is not None:
                记录['code']=码名
        系统调用=getattr(源,'syscall',None)
        if isinstance(系统调用,str):
            记录['syscall']=系统调用
        路径=getattr(源,'filename',None)
        if isinstance(路径,str):
            记录['path']=路径
        return 记录

def 归整派生错误(错误:object, 程序:str)->dict:
    '按上游 Node spawn 错误形状归整起始失败：ENOENT/EACCES 指回程序，其余只给类型'
    if isinstance(错误,OSError):
        系统码=getattr(错误,'winerror',None)
        码=派生错误码表.get(系统码) if isinstance(系统码,int) else None
        if 码 is None:
            错误号=错误.errno
            码名=errno.errorcode.get(错误号) if isinstance(错误号,int) else None
            if 码名 in ('ENOENT','EACCES','EPERM','EFTYPE'):
                码=码名
        if 码 in ('ENOENT','EACCES'):
            return {'name':'Error','message':'spawn '+程序+' '+码,'code':码,'syscall':'spawn '+程序,'path':程序}
        if 码 is not None:
            return {'name':'Error','message':'spawn '+码,'code':码,'syscall':'spawn'}
    return 运行器协议工具.序列化运行器错误(错误)
