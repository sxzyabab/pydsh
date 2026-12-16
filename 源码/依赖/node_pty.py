# 用 subprocess 拉起本地会话。本机有标准库 pty 时分配伪终端，否则三路走管道。
# 返回值上的是伪终端标明哪一种。没有主端就不是伪终端。
# 仅供 pydsh 内相对导入；禁止再以顶层名 import node_pty。

import os,signal,struct,threading#路径、信号、窗尺寸与关闭互斥
from queue import Queue as 队列#读线程交给调用方的块
from subprocess import Popen as 拉起进程,PIPE as 管道,STDOUT as 并到标准输出#拉起、管道与标准错误并入标准输出

__all__=['启动','进程会话']#公开启动函数与会话

class 进程会话:#subprocess 拉起的本地会话
    """本地会话。是伪终端为真时读端和写端是同一个 pty 主端；为假时读端是 stdout、写端是 stdin。"""
    def __init__(自身,进程,是伪终端,读端,写端):
        """钉进程和两端。管道会话不设主端。"""
        自身.进程=进程#Popen
        自身.pid=进程.pid#进程号
        自身.是伪终端=是伪终端#调用方靠这个分辨
        自身.读端=读端#pty 主端或 stdout
        自身.写端=写端#pty 主端或 stdin
        自身.已关闭=False#关闭只做一次
        自身.关锁=threading.Lock()#关闭互斥
        自身.读队列=队列()#已读出的块，空字节表示结束
        def 读入队列():#会话一创建就开始收，避免管道写满
            """把读端收进队列。结束时放一个空字节；管道在这里关掉。"""
            try:#收到结束或读端被关
                while True:#直到结束
                    try:#读一块
                        if 自身.是伪终端:#主端
                            块=os.read(自身.读端,4096)#读主端
                        else:#管道
                            块=os.read(自身.读端.fileno(),4096)#读标准输出
                    except OSError:#对端或本端已关
                        break#结束
                    if not 块:#EOF
                        break#结束
                    自身.读队列.put(块)#交给调用方
            finally:#无论怎么结束都通知一次
                自身.读队列.put(b'')#结束标记
                if not 自身.是伪终端:#伪终端主端由等待结束关
                    自身.关闭()#关管道两端
        读线程=threading.Thread(target=读入队列,daemon=True)#读线程
        读线程.start()#启动返回前已经在读

    def 写入(自身,数据):
        """把输入写给子进程。文本按 utf-8。"""
        if isinstance(数据,str):#文本
            数据=数据.encode('utf-8')#转字节
        elif not isinstance(数据,bytes):#其它缓冲
            数据=bytes(数据)#收成 bytes
        端=自身.写端 if 自身.是伪终端 else 自身.写端.fileno()#主端或管道
        已写=0#已写字节
        while 已写<len(数据):#写完
            写出=os.write(端,数据[已写:])#可能短写
            if 写出<=0:#没有写下
                raise OSError('write returned 0')#拒绝空转
            已写+=写出#前进

    def 读取(自身):
        """取出一块。空字节表示结束。"""
        return 自身.读队列.get()#没有数据就等

    def 调整尺寸(自身,列,行):
        """改伪终端窗尺寸。管道会话没有窗。"""
        if not 自身.是伪终端:#没有主端
            raise OSError('no pty')#拒绝
        import fcntl,termios#ioctl
        包=struct.pack('HHHH',int(行 or 24),int(列 or 80),0,0)#行列
        fcntl.ioctl(自身.读端,termios.TIOCSWINSZ,包)#设尺寸

    def 发信号(自身,信号名=None):
        """不再向会话发信号，进程继续跑。"""
        _=信号名#调用方给出的信号名不用

    def 等待结束(自身):
        """阻塞到进程退出。伪终端关掉主端。返回 exitCode 与 signal。"""
        码=自身.进程.wait()#阻塞到退出
        信号编号=0#非信号
        退出码=码 if 码 is not None else 0#缺省 0
        if os.name=='posix' and 码 is not None and 码<0:#死于信号
            信号编号=-码#信号编号
            退出码=0#死于信号时退出码另计
        if 自身.是伪终端:#主端要关掉，读才会结束
            自身.关闭()#关主端
        return {'exitCode':退出码,'signal':信号编号}#退出事实

    def 关闭(自身):
        """关掉读端和写端。重复调用直接返回。"""
        with 自身.关锁:#只关一次
            if 自身.已关闭:#已关
                return#结束
            自身.已关闭=True#记下
        if 自身.是伪终端:#读端写端是同一个主端
            try:#可能已关
                os.close(自身.读端)#关主端
            except OSError:#已关
                pass#退出事实仍要能返回
            return#结束
        try:#可能已关
            自身.写端.close()#关标准输入
        except OSError:#已关
            pass#退出事实仍要能返回
        try:#可能已关
            自身.读端.close()#关标准输出
        except OSError:#已关
            pass#退出事实仍要能返回

def 启动(文件,参数=None,环境=None,工作目录=None,行=None,列=None):
    """有标准库 pty 时分配伪终端，否则用管道拉起。返回进程会话。"""
    参数表=list(参数) if 参数 is not None else []#参数
    if os.name!='posix':#标准库 pty 只在 posix 上
        进程=拉起进程([文件]+参数表,stdin=管道,stdout=管道,stderr=并到标准输出,cwd=工作目录,env=环境,bufsize=0)#管道拉起
        return 进程会话(进程,False,进程.stdout,进程.stdin)#管道会话，是伪终端为假
    import pty#标准库伪终端
    主端,从端=pty.openpty()#分配
    try:#设尺寸并拉起，失败则关掉两端
        if 行 is not None or 列 is not None:#要设尺寸
            import fcntl,termios#ioctl
            包=struct.pack('HHHH',int(行 or 24),int(列 or 80),0,0)#行列
            fcntl.ioctl(主端,termios.TIOCSWINSZ,包)#设
        进程=拉起进程([文件]+参数表,stdin=从端,stdout=从端,stderr=从端,cwd=工作目录,env=环境,start_new_session=True,close_fds=True)#从端拉起
    except Exception:#失败
        os.close(主端)#关主
        os.close(从端)#关从
        raise#原样
    os.close(从端)#父进程只留主端
    return 进程会话(进程,True,主端,主端)#伪终端会话，是伪终端为真
