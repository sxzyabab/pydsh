'跨进程写所有权锁，覆盖一个会话产物目录的整个写句柄生命周期'
from __future__ import annotations
import os,sys
from ....基础设施.通用工具 import 建私有目录
from ..异常 import 会话已有写主错误

__all__=['租约文件名','会话写租约']

租约文件名='session.lock'#锁文件名

if sys.platform=='win32':
    import msvcrt
else:
    import fcntl


class 会话写租约:
    '一把已持写锁；释放关闭描述符或句柄'
    def __init__(自身,种类:str,句柄:object,路径:str|None=None):#仅内部构造
        '记下已持锁'
        自身.种类=种类#posix或win32
        自身.句柄=句柄#文件对象或句柄
        自身.路径=路径
        自身.已释放=False

    def 释放(自身):
        '通过关闭描述符释放内核锁。幂等'
        if 自身.已释放:
            return
        自身.已释放=True
        if 自身.种类=='win32':
            try:
                自身.句柄.seek(0)
                msvcrt.locking(自身.句柄.fileno(),msvcrt.LK_UNLCK,1)
            except OSError:#解锁失败忽略
                pass
        else:
            try:
                fcntl.flock(自身.句柄.fileno(),fcntl.LOCK_UN)
            except OSError:#解锁失败忽略
                pass
        自身.句柄.close()

    @staticmethod
    def 取得(目录:str,标识:str)->会话写租约:
        '取得会话目录的内核写锁（同步）'
        建私有目录(目录)
        路径=os.path.join(目录,租约文件名)

        #Windows 先占一字节，再试非阻塞锁；争用改报已有写主
        if sys.platform=='win32':
            文件=open(路径,'a+b')
            try:
                文件.seek(0)
                if 文件.read(1)==b'':
                    文件.write(b'\0')
                    文件.flush()
                文件.seek(0)
                msvcrt.locking(文件.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:
                文件.close()
                raise 会话已有写主错误(标识)
            return 会话写租约('win32',文件,路径)

        #POSIX 最多三轮：锁住后核对 inode，被换掉就重试
        for 尝试序号 in range(3):
            文件=open(路径,'a+b')
            try:
                try:
                    fcntl.flock(文件.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    文件.close()
                    raise 会话已有写主错误(标识)
                锁定状态=os.fstat(文件.fileno())
                try:
                    当前=os.stat(路径)
                except FileNotFoundError:
                    当前=None
                if 当前 is not None and 当前.st_ino==锁定状态.st_ino and 当前.st_dev==锁定状态.st_dev:
                    return 会话写租约('posix',文件,路径)
            except 会话已有写主错误:
                raise
            except OSError:
                文件.close()
                raise
            文件.close()
        raise 会话已有写主错误(标识)
