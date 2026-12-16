'一次 SSH 远端进程的启动：PTY 终端分支与管道普通分支'
import base64,threading,time
from ...子进程.本地子进程 import 输出收集器,准备受管进程绑定
from .异常 import ssh错误
from .远端转发 import 收集输出转发

__all__=['启动一次']

def 启动一次(进程表,标识,记录):
    '所有数据通道已认证后启动，认证的套接字取自各端点的 socket'
    请求=记录.请求
    上下文=进程表.上下文
    工作目录=上下文.fs.进程路径(上下文.fs.解析(请求['cwd'],{}))
    环境={} if 'env' not in 请求 else {环境键:(None if 环境值 is None else 环境值) for 环境键,环境值 in 请求['env'].items()}
    #终端单独走 PTY，输出转到已认证套接字
    if 请求.get('terminal') is not None:
        _启动终端(进程表,标识,记录,请求,工作目录,环境)
        return
    _启动普通(进程表,标识,记录,请求,工作目录,环境)

def _启动终端(进程表,标识,记录,请求,工作目录,环境):
    'PTY 分支：输出线程转发到已认证套接字，监视线程写完成观察'
    上下文=进程表.上下文
    终端规格={
        'argv':请求['argv'],
        'cwd':工作目录,
        'env':{环境键:环境值 for 环境键,环境值 in 环境.items() if 环境值 is not None},#去掉值为空的墓碑
        'graceMs':请求['graceMs'],
    }
    终端规格.update(请求['terminal'])
    终端=上下文.subprocess.启动终端(终端规格)
    记录.终端=终端
    套接字对象=记录.端点表['terminal'].套接字
    输出完成=threading.Event()

    def 转发输出():
        '直到输出结束。转发出错也只表示输出到此为止'
        try:
            for 数据块 in 终端.output:
                套接字对象.写(数据块 if isinstance(数据块,bytes) else 数据块.encode('utf-8'))
        except BaseException:#转发出错就停，结局交给退出观察
            pass
        finally:
            输出完成.set()
    输出线程=threading.Thread(target=转发输出)
    输出线程.daemon=True
    输出线程.start()

    def 监视终端退出():
        '等终端自己退出。成功写下完成观察；shell 活动留给客户端回收，否则等输出结束后记住'
        try:
            终端.done.wait()
            if 终端.退出错误 is not None:
                raise 终端.退出错误
            结局=终端.退出事实[0]
        except Exception as 错误:
            记录.完成错误=错误
            记录.完成门.set()
            try:
                进程表._失败收尾(标识,记录)
            except Exception as 收尾错误:
                上下文.日志.警告(f'SSH 进程收尾失败：{收尾错误}')
            return
        记录.完成值={'outcome':结局,'spills':{},'collected':{}}
        记录.完成门.set()
        if 请求.get('terminal') is not None and 请求['terminal'].get('shellActivity') is True:
            return#shell 活动留给客户端回收
        try:
            输出完成.wait()
            进程表._记住完成(标识,记录)
        except Exception as 错误:
            上下文.日志.警告(f'SSH 进程收尾失败：{错误}')
    threading.Thread(target=监视终端退出,daemon=True).start()

def _启动普通(进程表,标识,记录,请求,工作目录,环境):
    '管道分支：收集模式推快照，管道模式直接复制'
    上下文=进程表.上下文
    输入输出=请求['stdio']
    规格={
        'argv':请求['argv'],
        'cwd':工作目录,
        'env':环境,
        'graceMs':请求['graceMs'],
        'stdio':{
            'stdin':输入输出['stdin'],
            'stdout':'pipe',
            'stderr':'pipe',
        },
    }
    if 输入输出.get('control') is not None:
        规格['stdio']['control']=输入输出['control']
    普通=上下文.subprocess.启动(规格)
    记录.普通=普通
    控制=普通.control
    if 记录.端点表.get('control') is not None and 控制 is None:
        raise ssh错误('远端子进程提供方没有建立 fd 7')
    收集器表={}
    停捕获=[]
    转发器表=[]
    流转发=[]
    for 流名 in ('stdout','stderr'):
        输出管道=getattr(普通,流名)
        模式=输入输出[流名]
        套接字对象=记录.端点表[流名].套接字
        _接一路输出(流名,输出管道,模式,套接字对象,收集器表,停捕获,转发器表,流转发)
    if 记录.端点表.get('stdin') is not None:
        _接标准输入(记录.端点表['stdin'].套接字,普通)
    if 记录.端点表.get('control') is not None:
        _接控制通道(控制,记录.端点表['control'].套接字)
    _挂退出监视(进程表,标识,记录,请求,普通,收集器表,停捕获,转发器表,流转发)

def _接一路输出(流名,输出管道,模式,套接字对象,收集器表,停捕获,转发器表,流转发):
    '收集模式接一个转发器，管道模式直接复制'
    if isinstance(模式,dict):
        溢出根=准备受管进程绑定().get('spillDir','')
        收集器=输出收集器(模式['maxBytes'],模式['spill']['maxBytes'] if 模式.get('spill') is not None else None,流名,溢出根)
        收集器表[流名]=收集器
        转发器=收集输出转发(套接字对象,收集器,模式['maxBytes'])
        转发器表.append(转发器)
        def 接收(数据块,收集器=收集器,转发器=转发器):
            '推入并提供'
            收集器.推入(数据块)
            转发器.提供()
        def 读收集(输出管道=输出管道,接收=接收):
            '读到 EOF'
            try:
                while True:
                    数据块=输出管道.read(65536) if hasattr(输出管道,'read') else None
                    if not 数据块:
                        break
                    接收(数据块)
            except OSError:
                pass
        读线程=threading.Thread(target=读收集)
        读线程.daemon=True
        读线程.start()
        def 停止(收集器=收集器):
            '封上收集。不毁还在读的流'
            收集器.封上()
        停捕获.append(停止)
        return
    def 管道(输出管道=输出管道,套接字对象=套接字对象,完成表=流转发):
        '管道直到结束。出错也把这一路标成结束'
        转发结束=threading.Event()
        def 复制():
            '复制'
            try:
                while True:
                    数据块=输出管道.read(65536) if hasattr(输出管道,'read') else None
                    if not 数据块:
                        break
                    套接字对象.写(数据块)
            except BaseException:#这一路到此为止，不冒泡
                pass
            finally:
                转发结束.set()
        线程=threading.Thread(target=复制)
        线程.daemon=True
        线程.start()
        完成表.append(转发结束)
    管道()

def _接标准输入(套接字对象,普通):
    '半关写，读方向进进程'
    套接字对象.结束写()
    def 转stdin():
        '直到结束'
        try:
            while True:
                数据块=套接字对象.读(65536)
                if not 数据块:
                    break
                普通.stdin.write(数据块)
            if hasattr(普通.stdin,'close'):
                普通.stdin.close()
        except OSError:
            pass
    入线程=threading.Thread(target=转stdin)
    入线程.daemon=True
    入线程.start()

def _接控制通道(通道,套接字对象):
    '双向复制，错误则互毁'
    def 去进程():
        '复制'
        try:
            while True:
                数据块=套接字对象.读(65536)
                if not 数据块:
                    break
                通道.write(数据块)
        except OSError:
            return#失败不毁另一边
    def 去套接字():
        '复制'
        try:
            while True:
                数据块=通道.read(65536) if hasattr(通道,'read') else None
                if not 数据块:
                    break
                套接字对象.写(数据块)
        except OSError:
            return
    threading.Thread(target=去进程,daemon=True).start()
    threading.Thread(target=去套接字,daemon=True).start()

def _挂退出监视(进程表,标识,记录,请求,普通,收集器表,停捕获,转发器表,流转发):
    '退出之后停捕获、等宽限，再写下完成观察'
    上下文=进程表.上下文

    def 记录收尾失败(错误):
        '完成观察交出之后的收尾失败没有调用方可接，记警告'
        上下文.日志.警告(f'SSH 进程收尾失败：{错误}')

    def 进程失败(错误):
        '停止捕获，写下完成失败并收尾'
        for 停止 in 停捕获:
            停止()
        记录.完成错误=错误
        记录.完成门.set()
        try:
            进程表._失败收尾(标识,记录)
        except Exception as 收尾错误:
            记录收尾失败(收尾错误)

    def 进程已退出(结局):
        '停捕获、结束转发器、等流或宽限、收 spill，写下完成观察后等进程范围静止再记住'
        #先停捕获并收尾转发，宽限到点或管道结束后再写完成观察
        for 停止 in 停捕获:
            停止()
        转发结束列表=[]
        for 转发器 in 转发器表:
            结束门=threading.Event()
            def 跑结束(转发器=转发器,结束门=结束门):
                '冲刷并关对等，然后放行'
                try:
                    转发器.结束()
                finally:
                    结束门.set()
            threading.Thread(target=跑结束,daemon=True).start()#不等冲刷，宽限和退出观察先走
            转发结束列表.append(结束门)
        def 流已收尾():
            '流转发结束或宽限到期后，收集 tail 与 spill 并写下完成观察'
            溢出={}
            收集快照={}
            for 流名 in ('stdout','stderr'):
                if 流名 not in 收集器表:
                    continue
                收集器=收集器表[流名]
                快照=收集器.快照()
                收集快照[流名]={'tail':base64.b64encode(快照['bytes']).decode('ascii'),'totalBytes':快照['totalBytes']}
                溢出读取=收集器.自偏移读取(0)
                if 溢出读取.get('spillPath') is not None:
                    溢出[流名]=溢出读取['spillPath']
            记录.完成值={'outcome':结局,'spills':溢出,'collected':收集快照}
            记录.完成门.set()
            try:
                普通.等待退出()
                for 结束门 in 流转发+转发结束列表:
                    结束门.wait()
                进程表._记住完成(标识,记录)
            except Exception as 错误:
                记录收尾失败(错误)
        if len(流转发)==0:#没有管道转发就不必等流
            流已收尾()
            return
        截止时刻=time.monotonic()+请求['graceMs']/1000.0
        while time.monotonic()<截止时刻:
            if all(结束门.is_set() for 结束门 in 流转发):
                break
            time.sleep(0.05)
        流已收尾()

    def 监视普通退出():
        '本地句柄的 done 是事件。置位后读退出事实'
        普通.done.wait()
        try:
            进程已退出(普通.退出事实[0])
        except Exception as 错误:
            进程失败(错误)
    threading.Thread(target=监视普通退出,daemon=True).start()
