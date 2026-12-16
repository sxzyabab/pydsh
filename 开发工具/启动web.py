'''开发用启动入口：只负责启动、调试配置与源码热重载。

本文件顶层不导入 pydsh，而且刻意不用包内的 输出镜像 与 插件调试ui：
整棵树可能坏在导入或建树之前，这一层恰恰要在那时候还能把现场留下来。
依赖被诊断的东西，就没法在它坏掉时工作，所以镜像与兜底页各在这里自带一份。

三层兜底，越靠后越简单：

一，镜像。在任何 pydsh 导入之前装上，进程随后做的一切都进 调试信息.txt。
二，包内的 /__debug__ 端点。树建起来了才挂得上，那一层能给出日志频道。
三，兜底页。连 pydsh 都导入不了时由本文件自己用标准库回答，页面上就是完整栈。
'''
import os,sys,traceback
from html import escape as 转义

################################  配置  ################################

主机='127.0.0.1'
主端口=8080
打开页面=True
调试=True#开发入口默认开插件调试界面
热重载=True#关掉时只跑一次，不监视源码
监视间隔秒=1#stat 方式每次采样的间隔。再短只会多占 CPU
本文件=os.path.abspath(__file__)
本目录=os.path.dirname(本文件)
项目根=os.path.dirname(本目录)
调试信息路径=os.path.join(本目录,'调试信息.txt')

################################  镜像  ################################


class 双写流:
    '同一段文本既给控制台也给文件。两路都写，带换行就刷，否则日志会成批迟到'
    def __init__(自身,控制台,文件):
        '记下两路目标'
        自身.控制台=控制台
        自身.文件=文件

    def write(自身,文本):
        '两路都写'
        自身.控制台.write(文本)
        自身.文件.write(文本)
        if '\n' in 文本:
            自身.flush()
        return len(文本)

    def flush(自身):
        '两路都刷'
        自身.控制台.flush()
        自身.文件.flush()

    def isatty(自身):
        '不是终端，让着色库自己决定不加控制序列'
        return False

    def fileno(自身):
        '转交控制台的描述符'
        return 自身.控制台.fileno()

    @property
    def buffer(自身):
        '转发底层字节流。werkzeug 之类的库会直接写 buffer'
        return 自身.控制台.buffer

    @property
    def encoding(自身):
        '报控制台的编码'
        return 自身.控制台.encoding

    def reconfigure(自身,**选项):
        '转发重配'
        return 自身.控制台.reconfigure(**选项)


def 装上镜像(截断):
    '''把控制台复制一份进 调试信息.txt。

    跑应用的那一份截断写，监视的那一份追加写：文件里因此总是最近一次运行的
    全部输出，而监视进程的 reload 记录不会被它覆盖掉。两路用各自的打开方式，
    追加那一侧走 O_APPEND，不会被另一侧的截断顶出空洞。'''
    for 流 in (sys.__stdout__,sys.__stderr__):
        if 流 is None:#重定向过，没有原始流
            continue
        重配=getattr(流,'reconfigure',None)
        if callable(重配):
            重配(encoding='utf-8',errors='backslashreplace',line_buffering=True)
    文件=open(调试信息路径,'w' if 截断 else 'a',encoding='utf-8',buffering=1)
    原文输出=sys.__stdout__ if sys.__stdout__ is not None else sys.stdout
    原文错误=sys.__stderr__ if sys.__stderr__ is not None else sys.stderr
    sys.stdout=双写流(原文输出,文件)
    sys.stderr=双写流(原文错误,文件)

################################  兜底页  ################################

兜底页头='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>启动失败</title></head><body style="font-family:ui-sans-serif,system-ui,sans-serif;
margin:0;padding:24px;background:#f6f7f9;color:#111827">
<h1 style="font-size:20px;margin:0 0 4px">启动失败</h1>
<p style="color:#6b7280;font-size:13px;line-height:1.6;margin:0 0 20px">
整棵树在导入或建树阶段就失败了，只能给出这一页。同一份栈也写进了 '''
兜底页中='''。修好后保存任意源码文件即可重启。
</p><pre style="background:#0f172a;color:#e2e8f0;padding:12px;border-radius:8px;
font-size:11px;line-height:1.5;overflow:auto;white-space:pre-wrap;
word-break:break-word;margin:0">'''
兜底页尾='</pre></body></html>'


def 起兜底页(文本,端口):
    '''连 pydsh 都导入不了时的最后一页。只用标准库。

    这一层要能在整棵树一行都导入不了的时候回答，所以不借用包内任何东西，
    也不借用 werkzeug。同一时刻端口上只有它一个监听者。'''
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    页=(兜底页头+转义(调试信息路径)+兜底页中+转义(文本)+兜底页尾).encode('utf-8')

    class 处理器(BaseHTTPRequestHandler):
        '任何路径都回这一页：此刻没有别的可给'
        def do_GET(自身):
            '整页'
            自身._回(True)

        def do_HEAD(自身):
            '只要头'
            自身._回(False)

        def _回(自身,带正文):
            '一条完整应答'
            自身.send_response(200)
            自身.send_header('Content-Type','text/html; charset=utf-8')
            自身.send_header('Content-Length',str(len(页)))
            自身.send_header('Cache-Control','no-store')
            自身.end_headers()
            if 带正文:
                自身.wfile.write(页)
        日志关掉=None#默认实现会往 stderr 刷每条请求，这里不要

        def log_message(自身,*参数):
            '不记访问日志'
            return

    return ThreadingHTTPServer((主机,端口),处理器)

################################  入口  ################################


def 跑():
    '建树并起 web 面，阻塞到它退出。当前进程就是应用进程'
    from pydsh.启动 import harness,启动参数
    实例=harness(启动参数(
        主机=主机,
        端口=主端口,
        打开页面=打开页面,
        调试=调试,
        工作根=os.getcwd(),
    ))
    try:
        实例.启动()
    except KeyboardInterrupt:
        print('收到中断，停掉服务')
        实例.停()


def 装上热重载():
    '''把 跑 交给 werkzeug reloader：父进程只监视与重启，跑的永远是重新拉起的那一份。

    监视面直接给项目根目录，由 werkzeug 自己递归收集：父进程没导入过 pydsh，
    它的模块表是空的，指不上。项目根下任何 .py 一改就重启。'''
    from werkzeug._reloader import run_with_reloader#定义处。serving 也从这里导入它
    print('热重载已开启，监视 '+项目根,flush=True)
    run_with_reloader(跑,interval=监视间隔秒,reloader_type='stat')


def 主():
    '''兜住启动链上的一切失败：留下现场，并且给出一页能读的东西。

    兜底页绑不上端口时不硬撑，把原因打到控制台就退出——那时候再起一个服务
    只会掩盖真正的失败。'''
    try:
        if 热重载:
            装上热重载()
        else:
            跑()
    except KeyboardInterrupt:
        print('收到中断')
    except Exception:
        文本=traceback.format_exc()
        traceback.print_exc()#进控制台与镜像
        try:
            服务器=起兜底页(文本,主端口)
        except OSError as 错误:
            print('兜底页也没能绑上 '+str(主端口)+'：'+str(错误),flush=True)
            raise
        print('启动失败，兜底页在 http://'+主机+':'+str(主端口)+'/ ，按 Ctrl+C 退出',flush=True)
        try:
            服务器.serve_forever()
        except KeyboardInterrupt:
            print('收到中断')
        finally:
            服务器.server_close()


if __name__=='__main__':
    跑应用=os.environ.get('WERKZEUG_RUN_MAIN')=='true'#热重载拉起的那一份
    装上镜像(截断=跑应用 or not 热重载)
    主()
