'按预算留下开头和结尾：文本可以切开，图像必须整块留下'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 持留结果:
    '留下的头尾，以及没留下的字节和图像数。头尾仍是模型内容块'
    开头:tuple
    结尾:tuple
    省略字节:int
    省略图像:int

def 适配文本(文本:str,预算:int,留末尾:bool,定价:可调用)->str:
    '在 token 只增不减的计价下，装进预算的最长一段连续文本'
    下界=0
    上界=len(文本)
    while 下界<上界:
        中点=(下界+上界+1)//2
        候选=文本[-中点:] if 留末尾 else 文本[:中点]
        if len(候选)==0 or 定价({'type':'text','text':候选})<=预算:
            下界=中点
        else:
            上界=中点-1
    return 文本[-下界:] if 留末尾 else 文本[:下界]

def 块统计(内容块列表:list)->tuple:
    '文本的 UTF-8 字节数，以及图像块个数'
    字节=0
    图像=0
    for 内容块 in 内容块列表:
        if 内容块['type']=='text':
            字节+=len(内容块['text'].encode('utf-8'))
        elif 内容块['type']=='image':
            图像+=1
    return 字节,图像

def 持留内容(内容:list,预算:int,定价:可调用)->持留结果:
    '从两头往中间留，不挪动块，也不把一张图切成半张'
    #先从开头装进一半预算，文本装不下就切一刀
    开头内容=[]
    结尾内容=[]
    头下标=0
    尾下标=len(内容)-1
    头字符=0
    剩余=(预算+1)//2
    while 头下标<=尾下标:
        内容块=内容[头下标]
        成本=定价(内容块)
        if 成本<=剩余:
            开头内容.append(内容块)
            剩余-=成本
            头下标+=1
            continue
        if 内容块['type']=='text':
            文本=适配文本(内容块['text'],剩余,False,定价)
            头字符=len(文本)
            if len(文本)>0:
                开头内容.append({'type':'text','text':文本})
        break

    #再从结尾装另一半；头尾落在同一块时只切剩下的字符
    剩余=预算//2
    while 尾下标>=头下标:
        当前块=内容[尾下标]
        if 尾下标==头下标 and 当前块['type']=='text':
            当前块={'type':'text','text':当前块['text'][头字符:]}
        成本=定价(当前块)
        if 成本<=剩余:
            结尾内容.append(当前块)
            剩余-=成本
            尾下标-=1
            continue
        if 当前块['type']=='text':
            文本=适配文本(当前块['text'],剩余,True,定价)
            if len(文本)>0:
                结尾内容.append({'type':'text','text':文本})
        break

    #结尾是倒着收的，翻回原顺序后用差值算出省略量
    结尾内容.reverse()
    全部字节,全部图像=块统计(内容)
    头字节,头图像=块统计(开头内容)
    尾字节,尾图像=块统计(结尾内容)
    return 持留结果(tuple(开头内容),tuple(结尾内容),全部字节-头字节-尾字节,全部图像-头图像-尾图像)

__all__=['持留内容','持留结果']
