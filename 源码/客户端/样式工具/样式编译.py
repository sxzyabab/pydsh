'样式描述的读取与 :global 外壳剥离。把 .module.css 原文变成能直接插进页面的声明'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from functools import cache as 缓存

__all__=['样式声明','样式编译工具']


@数据类(frozen=True)
class 样式声明:
    '一份可以直接插进页面的样式。文本已经是最终形态，取到就能用'
    标识:str
    文本:str


class 样式编译工具:
    '样式描述的读取与 :global 外壳剥离'

    @staticmethod
    @缓存
    def 读取文件(路径名:str)->str:
        '样式文件原文。同一个文件只读一次盘'
        with open(路径名,encoding='utf-8') as 句柄:
            return 句柄.read()

    @staticmethod
    def 读取样式(描述:dict)->样式声明:
        '把一份样式描述收成 样式声明。描述是 dict：样式类型 只认 css字符串 与 css文件'
        类型=描述['样式类型']
        内容=描述['内容']
        if 类型=='css文件':
            原文=样式编译工具.读取文件(str(内容))#Path 与 str 都在这里统一成已读入的文本
        elif 类型=='css字符串':
            原文=内容
        else:
            raise ValueError('样式类型 只能是 css字符串 或 css文件: '+str(类型))
        return 样式声明(标识=描述['ID'],文本=样式编译工具.去掉全局包装(原文))

    @staticmethod
    def 收样式描述表(描述表:list|tuple|None)->tuple:
        '把组件交上来的描述表收成 样式声明 元组。None 与空表都收成空元组'
        if 描述表 is None:
            return ()
        结果=[]
        for 描述 in 描述表:
            结果.append(样式编译工具.读取样式(描述))
        return tuple(结果)

    @staticmethod
    def 去掉全局包装(原文:str)->str:
        '拆掉 :global(...) 外壳，留下里面的选择器'
        出=[]
        下标=0
        长度=len(原文)
        while 下标<长度:
            起=原文.find(':global(',下标)
            if 起<0:
                出.append(原文[下标:])
                break
            出.append(原文[下标:起])
            游=起+len(':global(')
            深度=1
            内起=游
            while 游<长度 and 深度>0:
                if 原文[游]=='(':
                    深度+=1
                elif 原文[游]==')':
                    深度-=1
                    if 深度==0:
                        break
                游+=1
            出.append(原文[内起:游])
            下标=游+1
        return ''.join(出)
