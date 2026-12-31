'本包私有引导入口：Linux 消费启动请求后 execve，Windows 走作业运行器'
from __future__ import annotations
lazy import json,os,subprocess,sys
lazy from subprocess import DEVNULL
lazy from .运行器启动 import 消费运行器选择,消费运行器请求,解析运行器目标参数,Windows运行器选择
lazy from .运行器协议 import 启动文件从定位,消费启动请求,发布运行结果,运行器协议工具,归整派生错误
lazy from .Linux范围 import Linux范围工具
lazy from .异常 import 本地子进程错误

终止轮询秒=0.05#轮询私有终止标记的间隔

def 运行Linux引导(定位:str,参数表:list)->int:
    '读启动请求，切到目标目录，替换当前进程映像'
    请求路径=定位
    目录=os.path.dirname(请求路径)
    错误路径=os.path.join(目录,'startup-error.json')
    try:
        with open(请求路径,'r',encoding='utf-8') as 文件:
            请求=json.loads(文件.read())
        os.unlink(请求路径)
    except (OSError,ValueError) as 错误:
        sys.stderr.write(str(错误))
        return 127
    if type(请求) is not dict or 'cwd' not in 请求 or 'env' not in 请求:
        return 127
    try:
        os.chdir(请求['cwd'])
        Linux范围工具.加载LinuxExecve()(参数表[0],参数表,请求['env'])
    except (OSError,本地子进程错误) as 错误:
        try:
            with open(错误路径,'x',encoding='utf-8') as 文件:
                文件.write('{"type":"error","error":{"name":"Error","message":'+repr(str(错误)).replace("'",'"')+'}}')
        except OSError:
            pass
        return 127
    return 0

def 终止目标树(孩子:object):
    '整树终止目标。taskkill 不可用时退回只杀直接子进程'
    try:
        subprocess.run(
            ['taskkill','/PID',str(孩子.pid),'/T','/F'],
            stdout=DEVNULL,stderr=DEVNULL,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
        )
    except OSError:
        try:
            孩子.kill()
        except OSError:
            pass

def 等待目标退出(孩子:object,文件:dict)->object:
    '等目标退出；期间见到终止标记就整树终止一次，然后继续等'
    已终止=False
    while True:
        try:
            return 孩子.wait(timeout=终止轮询秒)
        except subprocess.TimeoutExpired:
            if 已终止 or not os.path.exists(文件['terminatePath']):
                continue
            已终止=True
            终止目标树(孩子)

def 写回结局(文件:dict,结果:dict)->bool:
    '把结局写进私有结果文件。写不进去返回 False，父侧按基础设施失败结算'
    try:
        发布运行结果(文件['resultPath'],结果)
    except OSError:
        return False
    return True

def 运行Windows引导(参数表:list)->int:
    'Windows 作业运行器：读私有启动请求，直通标准流拉起目标，把结局写进结果文件'
    if len(参数表)==0 or 参数表[0]=='':
        return 127
    定位=消费运行器请求()
    if 定位 is None:
        return 127
    try:
        文件=启动文件从定位(定位)
    except 本地子进程错误:
        return 127
    #失败也走结果文件：运行器的标准流已经属于目标，不能往上面写任何诊断
    try:
        请求=消费启动请求(文件['requestPath'])
        孩子=subprocess.Popen(参数表,cwd=请求['cwd'],env=请求['env'])
    except BaseException as 错误:
        写回结局(文件,{'type':'error','error':归整派生错误(错误,参数表[0])})
        return 127
    try:
        退出码=等待目标退出(孩子,文件)
    except BaseException as 错误:
        写回结局(文件,{'type':'error','error':运行器协议工具.序列化运行器错误(错误)})
        return 127
    值=退出码 if isinstance(退出码,int) and not isinstance(退出码,bool) and 退出码>=0 else 0
    if not 写回结局(文件,{'type':'target-exit','exitCode':值}):
        return 127
    return 0

def 主()->int:
    '按选择器分流'
    选择=消费运行器选择()
    if 选择 is None:
        return 127
    参数表=解析运行器目标参数(sys.argv[1:])
    if 选择==Windows运行器选择:
        return 运行Windows引导(参数表)
    return 运行Linux引导(选择,参数表)

if __name__=='__main__':
    sys.exit(主())
