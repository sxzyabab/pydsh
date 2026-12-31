'打包的 ripgrep。不走系统里的 rg，也不走远程下载'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,sys,threading
lazy from ...子进程.子进程 import 启动规格
if 仅类型检查:
    from ...子进程.子进程 import 子进程运行时,句柄
__all__=['ripgrep工具','启动','读取行']

路径锁=threading.Lock()
已解析路径=None

class ripgrep工具:
    '打包 ripgrep 可执行文件的进程内解析'

    @staticmethod
    def 解析路径()->str:
        '进程内只解析一次。没有附属程序就拒绝，不改用 PATH 里的 rg'
        global 已解析路径
        with 路径锁:
            if 已解析路径 is None:
                可执行=sys.executable
                if os.name=='nt':
                    目录,文件名=os.path.split(可执行)
                    名字,_扩展=os.path.splitext(文件名)
                    路径=os.path.join(目录,名字+'-rg.exe')
                else:
                    路径=可执行+'-rg'
                if '.asar' in 路径:
                    路径=路径.replace('.asar','.asar.unpacked',1)
                if not os.path.isfile(路径):
                    raise RuntimeError('packaged ripgrep executable was not found')
                已解析路径=os.path.abspath(路径)
            return 已解析路径

def 启动(子进程:子进程运行时,规格:启动规格)->句柄:
    'argv 只含 rg 参数。这里补上可执行文件和 --no-config，避免外部环境打开预处理器'
    可执行=ripgrep工具.解析路径()
    return 子进程.启动(启动规格(
        tuple([可执行,'--no-config',*list(规格.参数)]),
        规格.工作目录,
        规格.标准流,
        规格.宽限毫秒,
        规格.环境,
    ))

def 读取行(句柄:句柄,分隔符:str,每行:可调用)->dict:
    '按换行或 NUL 读出 UTF-8 记录。回调返回假就终止进程并不再交出剩余记录'
    输出=句柄.标准输出
    if 输出 is None:
        句柄.终止()
        句柄.等待退出()
        raise RuntimeError('ripgrep requires piped stdout')
    停止=False
    读完=threading.Event()
    读错误=[]

    def 读():
        '在管道上切记录。管道不读满，进程的退出事实不会到来'
        nonlocal 停止
        待处理=''
        try:
            while True:
                块=输出.read(65536)
                if not 块:
                    break
                if isinstance(块,bytes):
                    块=块.decode('utf-8','replace')
                if 停止:
                    continue
                待处理=待处理+块

                # 分隔符可能落在两块之间，切完剩下的留到下一块
                while True:
                    位置=待处理.find(分隔符)
                    if 位置<0:
                        break
                    行=待处理[:位置]
                    待处理=待处理[位置+len(分隔符):]
                    if 每行(行) is False:
                        停止=True
                        待处理=''
                        句柄.终止()
                        break
            if (not 停止) and len(待处理)>0 and 每行(待处理) is False:
                停止=True
                句柄.终止()
        except Exception as 错误:
            读错误.append(错误)
            句柄.终止()
        finally:
            读完.set()

    threading.Thread(target=读,daemon=True).start()
    句柄.完成.wait()
    结局=句柄.退出事实[0]
    读完.wait()
    句柄.等待退出()
    if len(读错误)>0:
        raise 读错误[0]
    return {'结局':结局,'已停止':停止}
