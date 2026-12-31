'''进程私有临时目录：惰性创建、按前缀分家、进程退出时摘空。

系统临时目录只有一份，谁都能往里放东西，名字也可预测。本包给每个用途开一个私有子目录：
名字带随机后缀，别人猜不到，也就无法预先在里面种符号链接。子目录归进程所有，
进程退出时只删空目录；里面还有文件说明它们被当作可留存的产物，删掉会破坏使用者。
'''
from __future__ import annotations
lazy import atexit,os,tempfile
lazy from threading import Lock as 互斥锁
__all__=['临时目录工具','临时目录根','清理空临时目录']

#前缀只影响目录名，便于在系统临时目录里认出残留是谁留的
前缀='pydsh-'

根锁=互斥锁()
已开目录=[]
默认根=None

def 临时目录根()->str:
    '''本进程私有临时目录的父目录，第一次用到时创建。

    固定前缀加随机后缀：随机后缀让别的进程无法预先在这个名字上放符号链接。
    '''
    global 默认根
    with 根锁:
        if 默认根 is None:
            默认根=tempfile.mkdtemp(prefix=前缀)
        已开目录.append(默认根)
        return 默认根

class 临时目录工具:
    '在进程私有根下开一次专用的子目录'

    @staticmethod
    def 开临时目录(用途:str)->str:
        '''在私有根下开一个这次专用的子目录，用途进目录名。

        调用方拿到目录后自己决定放什么、什么时候删；本包只在进程退出时摘空，
        因此留着文件的目录会保留下来供排查。
        '''
        with 根锁:
            目录=tempfile.mkdtemp(prefix=用途+'-',dir=临时目录根())
            已开目录.append(目录)
            return 目录


def 清理空临时目录():
    '进程退出时删掉所有已经空的目录。非空说明里面是可留存的产物，保留原样'
    with 根锁:
        待清=list(reversed(已开目录))
        已开目录.clear()
    for 目录 in 待清:
        try:
            os.rmdir(目录)
        except OSError:
            pass#非空、已不存在或正被占用，都不能改退出码

atexit.register(清理空临时目录)
