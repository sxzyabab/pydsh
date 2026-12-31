'''每个 harness 主目录一份不绑定账号的匿名用户id，反馈用它串起同一次安装。本进程按解析后的标识文件路径记住它，同一路径只读一次盘，文件中途被删仍用记住的值。'''
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用
lazy from uuid import UUID,uuid4 as 生成随机标识
lazy from ...工具.标识构造 import 标识构造工具
lazy from ...工具.主目录路径 import 主目录路径工具

__all__=['匿名用户id文件名','匿名用户id工具']

匿名用户id文件名='.anonymous-user-id'
路径到标识={}

class 匿名用户id工具:
    '读写主目录里的匿名用户id文件'

    @staticmethod
    def 读取持久id(文件:str)->str|None:
        '文件没有、读不了，或不是带连字符的小写 UUID 时返回 None'
        try:
            with open(文件,'r',encoding='utf-8') as 句柄:
                文本=句柄.read()
        except OSError:
            return None
        标识文本=文本.strip()
        try:
            解析=UUID(标识文本)
        except ValueError:
            return None
        if str(解析)!=标识文本.lower():
            return None
        return 标识构造工具.标识构造(标识文本)

    @staticmethod
    def 写入一行(文件:str,文本:str,独占:bool):
        '换行用 LF。独占时文件已经存在就失败，好让后到的一方改读赢家'
        def 打开文件(路径:str,标志:int)->int:
            '调用方只传入路径和标志'
            return os.open(路径,标志)
        模式='x' if 独占 else 'w'
        with open(文件,模式,encoding='utf-8',newline='\n',opener=打开文件) as 句柄:
            句柄.write(文本)

    @staticmethod
    def 获取或创建匿名用户id(环境:object|None=None,生成标识:可调用|None=None)->str:
        """返回主目录里的匿名用户 id。第一次用的时候创建，并尽量写到磁盘。
        同一进程按解析后的路径只读一次。文件中途被删，仍返回已经记住的 id。
        两个人同时第一次创建时，没抢到创建的一方改用对方写下的 id。
        主目录写不了时，仍返回这次生成的 id。
        """
        文件=os.path.join(主目录路径工具.解析主目录(None,os.environ if 环境 is None else 环境),匿名用户id文件名)
        if 文件 in 路径到标识:
            return 路径到标识[文件]
        标识=匿名用户id工具.读取持久id(文件)
        if 标识 is None:
            if 生成标识 is None:
                标识=标识构造工具.标识构造(str(生成随机标识()))
            else:
                标识=标识构造工具.标识构造(str(生成标识()))
            try:
                os.makedirs(os.path.dirname(文件),exist_ok=True)
                匿名用户id工具.写入一行(文件,f'{标识}\n',True)
            except OSError:
                赢家标识=匿名用户id工具.读取持久id(文件)
                if 赢家标识 is not None:
                    路径到标识[文件]=赢家标识
                    return 赢家标识
                try:
                    匿名用户id工具.写入一行(文件,f'{标识}\n',False)
                except OSError:
                    #主目录不可写。调用方仍拿到这次生成的 id
                    pass
        路径到标识[文件]=标识
        return 标识
