'有界输出尾与私有溢出文件，供进程提供方共用'
from __future__ import annotations
import atexit,os,tempfile
from collections import deque as 双端队列
from dataclasses import dataclass as 数据类
from threading import Lock as 互斥锁
from secrets import token_hex
from ...基础设施.通用工具 import 重载运算符
from ..子进程.类型 import 一次读取,一路收集

__all__=('准备受管进程绑定','输出收集器')

溢出计数=0
默认溢出目录=None
溢出锁=互斥锁()

def 私有溢出目录()->str:
    '默认溢出位置：OS tmpdir 下按进程私有的目录，惰性创建'
    global 默认溢出目录
    with 溢出锁:
        if 默认溢出目录 is None:
            默认溢出目录=tempfile.mkdtemp(prefix='dsh-subprocess-')
            try:
                os.chmod(默认溢出目录,0o700)#仅属主
            except OSError:#Windows 上 chmod 可能没有目录语义
                pass
        return 默认溢出目录

def 退出时摘空溢出目录():
    '进程退出时：目录从未溢出则删除；有完成溢出文件则保留'
    if 默认溢出目录 is None:
        return
    try:
        os.rmdir(默认溢出目录)
    except OSError:#ENOENT、ENOTEMPTY、EBUSY、EPERM 不得改退出码
        pass

atexit.register(退出时摘空溢出目录)

@数据类(frozen=True)
class 受管进程绑定:
    '启动前准备好的溢出目录'
    溢出目录:str

def 准备受管进程绑定(内部:dict|None=None)->受管进程绑定:
    '在启动受管原生进程前准备可失败的输出存储'
    if 内部 is None:
        内部={}
    if 'spillDir' in 内部 and 内部['spillDir'] is not None:
        return 受管进程绑定(内部['spillDir'])
    return 受管进程绑定(私有溢出目录())

class 输出收集器:
    '用有界内存尾收集一路流；有溢出上限时第一次溢出就创建溢出文件'
    def __init__(自身,最大字节:int,最大溢出字节:int|None,标签:str,溢出目录:str):
        '构造有界收集器'
        自身.块列表=双端队列()#丢头是 O(1)
        自身.字节=0
        自身.已丢=False
        自身.溢出fd=None
        自身.溢出文件=None
        自身.溢出已关=最大溢出字节 is None#没配溢出上限就永不写文件
        自身.总量=0
        自身.最大字节=最大字节
        自身.最大溢出字节=最大溢出字节
        自身.标签=标签#写进溢出文件名
        自身.溢出目录=溢出目录
        自身.锁=互斥锁()

    @重载运算符('<<')
    def 推入(自身,数据块:object):
        '吞下一块流数据，计入整路流总量并维护内存尾与溢出'
        if isinstance(数据块,str):
            数据块=数据块.encode('utf-8')
        elif not isinstance(数据块,bytes):
            数据块=bytes(数据块)
        with 自身.锁:
            自身.总量+=len(数据块)
            会撑破=自身.字节+len(数据块)>自身.最大字节
            if not 自身.溢出已关 and (会撑破 or 自身.溢出fd is not None):
                自身.全部溢出(数据块)
            自身.块列表.append(数据块)
            自身.字节+=len(数据块)
            while 自身.字节>自身.最大字节:#从最旧的块丢掉超出的字节
                最旧块=自身.块列表[0]
                超额=自身.字节-自身.最大字节
                if len(最旧块)<=超额:
                    自身.块列表.popleft()
                    自身.字节-=len(最旧块)
                else:
                    自身.块列表.popleft()
                    自身.块列表.appendleft(最旧块[超额:])
                    自身.字节-=超额
                自身.已丢=True

    def 全部溢出(自身,数据块:bytes):
        '惰性打开溢出文件并追加本块；此前各块只在第一次补写'
        global 溢出计数
        if 自身.最大溢出字节 is not None and 自身.总量>自身.最大溢出字节:
            自身.作废溢出()
            return
        if 自身.溢出fd is None:
            with 溢出锁:
                溢出计数+=1
                序号=溢出计数
            自身.溢出文件=os.path.join(自身.溢出目录,'dsh-subprocess-'+str(os.getpid())+'-'+str(序号)+'-'+token_hex(6)+'-'+自身.标签+'.log')
            自身.溢出fd=os.open(自身.溢出文件,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)#独占创建，仅属主
            for 先前 in 自身.块列表:
                os.write(自身.溢出fd,先前)
        os.write(自身.溢出fd,数据块)

    def 作废溢出(自身):
        '一旦文件再也装不下完整流，就停止溢出并删掉文件'
        fd=自身.溢出fd
        文件=自身.溢出文件
        自身.溢出fd=None
        自身.溢出文件=None
        自身.溢出已关=True
        if fd is not None:
            try:
                os.close(fd)
            except OSError:#关掉失败就把描述符放回去，留给收尾再试
                自身.溢出fd=fd
        if 文件 is not None:
            try:
                os.unlink(文件)
            except OSError:
                pass

    def 自偏移读取(自身,起始字节:int)->一次读取:
        '按整路流字节坐标做增量读取：返回自起始字节起推入的全部内容'
        with 自身.锁:
            窗口起点=自身.总量-自身.字节
            缓冲=b''.join(自身.块列表)
            有损=起始字节<窗口起点
            切片=缓冲 if 有损 else 缓冲[起始字节-窗口起点:]#有损就交整段尾
            溢出路径=自身.溢出文件
            return 一次读取(切片.decode('utf-8','replace'),自身.总量,有损,溢出路径)

    def 快照(自身)->dict:
        '拷贝保留的原始尾及其在完整观察流中的位置'
        with 自身.锁:
            return {'bytes':b''.join(自身.块列表),'totalBytes':自身.总量}

    def 封上(自身):
        '流结束后关掉溢出文件；失败的 close 停止广告溢出路径'
        with 自身.锁:
            if 自身.溢出fd is None:
                return
            try:
                os.close(自身.溢出fd)
            except OSError:#回写失败就不再广告路径，内存尾仍在
                自身.溢出文件=None
            自身.溢出fd=None

    def 结算(自身)->一路收集:
        '封上溢出文件并返回最终输出'
        自身.封上()
        with 自身.锁:
            return 一路收集(b''.join(自身.块列表).decode('utf-8','replace'),自身.已丢,自身.溢出文件)
