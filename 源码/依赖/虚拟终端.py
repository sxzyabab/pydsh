'''本地虚拟终端原语。POSIX 用标准库 pty 分配伪终端，Windows 用 pywinpty 的 ConPTY/WinPTY 后端分配伪终端'''

import errno,os,select,time
from array import array as 数组
from dataclasses import dataclass as 数据类
from functools import partial as 部分应用
from subprocess import Popen as 拉起进程
from threading import Lock as 互斥锁
if os.name=='posix':
    import fcntl,pty,termios
if os.name=='nt':
    from subprocess import list2cmdline as 拼命令行
    from winpty import PTY as 终端设备,WinptyError as 伪终端错误

__all__=('启动','虚拟终端会话','退出状态')

@数据类(frozen=True)
class 退出状态:
    '本地进程结束后的退出事实。死于信号时退出码为 None、信号为信号编号；Windows 没有信号，信号恒为 None'
    退出码:int|None
    信号:int|None

class 虚拟终端会话:
    '本地伪终端会话的共同事实。平台会话对象都提供读取、写入、调整尺寸、等待结束与关闭'
    def __init__(自身,进程号:int):
        '记下顶层进程号，会话初始未关闭'
        自身.进程号=进程号
        自身.是伪终端=True
        自身.已关闭=False
        自身.关闭锁=互斥锁()

class Posix终端会话(虚拟终端会话):
    'POSIX 伪终端会话：主端文件描述符负责读写与窗口调整，子进程接在从端上'
    def __init__(自身,进程:object,主端:int):
        '绑定已拉起的子进程和主端描述符'
        super().__init__(进程.pid)
        自身.进程=进程
        自身.主端=主端
        自身.读锁=互斥锁()

    def 读取(自身,最多字节:int=65536)->bytes:
        '阻塞读取一块输出字节；从端全部关闭或本端关闭后返回空字节'
        while not 自身.已关闭:
            with 自身.读锁:
                if 自身.已关闭:
                    return b''
                try:
                    可读,_,_=select.select([自身.主端],[],[],0.05)
                except (OSError,ValueError):#主端已关闭
                    return b''
                if not 可读:
                    continue
                try:
                    数据=os.read(自身.主端,最多字节)
                except OSError as 错误:
                    if 错误.errno in (errno.EIO,errno.EBADF):#从端已全部关闭或主端已关闭
                        return b''
                    raise
            if not 数据:
                return b''
            return 数据
        return b''

    def 写入(自身,数据:object):
        '把输入写给子进程。文本按 UTF-8 编码，字节与缓冲原样送出'
        if 自身.已关闭:
            raise OSError('虚拟终端：会话已关闭，不能写入子进程输入')
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        elif not isinstance(数据,bytes):
            数据=bytes(数据)
        已写=0
        while 已写<len(数据):
            写出=os.write(自身.主端,数据[已写:])
            if 写出<=0:
                raise OSError('虚拟终端：写入没有进展，不能写完子进程输入')
            已写+=写出

    def 调整尺寸(自身,列数:int,行数:int):
        '修改伪终端窗口尺寸并通知前台应用'
        if 自身.已关闭:
            raise OSError('虚拟终端：会话已关闭，不能调整窗口尺寸')
        尺寸=数组('H',[int(行数),int(列数),0,0])#winsize 依次是行、列、宽像素、高像素
        fcntl.ioctl(自身.主端,termios.TIOCSWINSZ,尺寸.tobytes())

    def 等待结束(自身)->退出状态:
        '阻塞到顶层进程退出，返回退出码与信号编号'
        等待码=自身.进程.wait()
        if 等待码<0:#POSIX 负退出码表示死于信号
            return 退出状态(None,-等待码)
        return 退出状态(等待码,None)

    def 关闭(自身):
        '关闭父进程这一端的主端描述符，重复调用无效果。不向子进程发信号'
        with 自身.关闭锁:
            if 自身.已关闭:
                return
            自身.已关闭=True
        with 自身.读锁:
            try:
                os.close(自身.主端)
            except OSError:#已经关闭
                pass

class Windows终端会话(虚拟终端会话):
    'Windows 伪终端会话：由 pywinpty 的 PTY 设备承担读写、尺寸调整与退出观测'
    def __init__(自身,设备:object):
        '记下已启动的 pywinpty PTY 与它的顶层进程号'
        自身.设备=设备
        super().__init__(设备.pid)

    def 读取(自身,最多字节:int=65536)->bytes:
        '阻塞读取一块输出；单块大小由 pywinpty 决定，最多字节仅作调用兼容。退出或关闭后返回空字节'
        if 自身.已关闭:
            return b''
        try:
            文本=自身.设备.read(True)
        except 伪终端错误 as 错误:
            if 自身.已关闭 or 自身.设备.iseof() or not 自身.设备.isalive():
                return b''
            raise OSError(f'虚拟终端：读取子进程输出失败：{错误}') from 错误
        if 自身.已关闭 or not 文本:
            return b''
        return 文本.encode('utf-8')

    def 写入(自身,数据:object):
        '把输入写给子进程。文本直接送出，字节与缓冲先按 UTF-8 解码'
        if 自身.已关闭:
            raise OSError('虚拟终端：会话已关闭，不能写入子进程输入')
        if isinstance(数据,bytes):
            文本=数据.decode('utf-8')
        elif isinstance(数据,str):
            文本=数据
        else:
            文本=bytes(数据).decode('utf-8')
        if len(文本)==0:
            return
        try:
            已写=自身.设备.write(文本)
        except 伪终端错误 as 错误:
            raise OSError(f'虚拟终端：写入子进程输入失败：{错误}') from 错误
        if 已写!=len(文本.encode('utf-8')):#pywinpty 返回写入的字节数
            raise OSError('虚拟终端：写入子进程输入未完成')

    def 调整尺寸(自身,列数:int,行数:int):
        '修改伪终端窗口尺寸并通知前台应用'
        if 自身.已关闭:
            raise OSError('虚拟终端：会话已关闭，不能调整窗口尺寸')
        try:
            自身.设备.set_size(int(列数),int(行数))
        except 伪终端错误 as 错误:
            raise OSError(f'虚拟终端：调整窗口尺寸失败：{错误}') from 错误

    def 等待结束(自身)->退出状态:
        '阻塞到顶层进程退出，返回退出码；Windows 没有信号，信号为 None'
        设备=自身.设备
        try:
            while 设备.isalive():
                time.sleep(0.05)
            退出码=设备.get_exitstatus()
        except 伪终端错误 as 错误:
            raise OSError(f'虚拟终端：等待子进程退出失败：{错误}') from 错误
        return 退出状态(退出码,None)

    def 关闭(自身):
        '取消挂起读取并标记会话已关闭，重复调用无效果。不向子进程发信号'
        with 自身.关闭锁:
            if 自身.已关闭:
                return
            自身.已关闭=True
        try:
            自身.设备.cancel_io()#唤醒阻塞中的读取
        except 伪终端错误:#没有挂起读取或进程已退出时取消失败可以忽略
            pass

def 启动(程序:str,参数:object=None,*,环境:object=None,工作目录:object=None,行数:int=24,列数:int=80)->虚拟终端会话:
    '启动本地进程并返回会话。POSIX 用标准库 pty 建立控制终端，Windows 用 pywinpty 分配伪终端'
    参数表=list(参数) if 参数 is not None else []
    行数=int(行数 or 24)#空值按原实现回落到默认行数
    列数=int(列数 or 80)#空值按原实现回落到默认列数
    if os.name=='nt':
        try:
            设备=终端设备(列数,行数)#自动选择后端：新系统用 ConPTY，旧系统退到 WinPTY
        except 伪终端错误 as 错误:
            raise OSError(f'虚拟终端：创建伪终端失败：{错误}') from 错误
        参数文本=拼命令行(参数表) if 参数表 else None
        环境文本=None
        if 环境 is not None:
            环境文本='\0'.join(f'{键}={值}' for 键,值 in 环境.items())+'\0'#CreateProcessW 的环境块以空项结束
        try:
            已启动=设备.spawn(程序,参数文本,工作目录,环境文本)
        except 伪终端错误 as 错误:
            raise OSError(f'虚拟终端：启动子进程失败：{错误}') from 错误
        if not 已启动:
            raise OSError(f'虚拟终端：启动子进程失败：{程序}')
        return Windows终端会话(设备)
    if os.name!='posix':
        raise RuntimeError('虚拟终端：当前平台没有可用的伪终端实现')
    主端,从端=pty.openpty()
    try:
        尺寸=数组('H',[行数,列数,0,0])#winsize 依次是行、列、宽像素、高像素
        fcntl.ioctl(从端,termios.TIOCSWINSZ,尺寸.tobytes())#子进程启动前就带上初始窗口
        登录终端=部分应用(os.login_tty,从端)#子进程成为会话首领并取得从端作为控制终端
        进程=拉起进程(
            [程序,*参数表],stdin=从端,stdout=从端,stderr=从端,cwd=工作目录,env=环境,
            preexec_fn=登录终端,pass_fds=(从端,),close_fds=True,#从端要活到 preexec 里的 login_tty
        )
    except BaseException:#拉起失败时归还描述符
        os.close(主端)
        os.close(从端)
        raise
    os.close(从端)#父进程只留主端
    return Posix终端会话(进程,主端)
