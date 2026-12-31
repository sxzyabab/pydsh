'当前表面投影与按字节封顶的渲染。保留是字节预算内容得下的对话，固定数据仍装不下时返回空'
from __future__ import annotations
lazy import math
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ...基础设施.通用工具 import utf8字节数

lazy from ...工具.输出保留 import 文本保留器
lazy from .序列化 import 会话引用序列化工具
lazy from .异常 import 会话引用读取失败

@数据类(frozen=True)
class 对话项:
    '投影出来的一条对话。原文留着，截断时只改文本和省略字节'
    角色:str
    文本:str
    检查点:bool
    原文:str
    省略字节:int

@数据类(frozen=True)
class 截断文本:
    '头尾截断后仍装得下的候选。省略字节是被丢掉的 UTF-8 字节'
    文本:str
    省略字节:int

@数据类(frozen=True)
class 引用保留:
    '一份装进预算的引用。数据和统计仍是模型看见的原键，捕获格式版本由调用方补上'
    数据:dict
    完整数据:dict
    统计:dict
    捕获格式版本:object=None

def 投影会话对话(快照:dict)->list:
    '投影当前用户/助手对话，排除工具、推理与注入上下文'
    对话=[]
    for 事件 in 快照['events']:
        种类=事件.类型
        if 种类=='user/message':
            数据=事件.数据
            出处=数据['source'] if 'source' in 数据 else None
            #检查点来源就是压缩自己写下的来源，形状是 {'kind':'compact-checkpoint'}
            检查点=isinstance(出处,dict) and 出处.get('kind')=='compact-checkpoint'
            if (not 检查点) and (not isinstance(出处,dict) or 出处['kind']!='user'):
                continue
            文本=会话引用投影工具.抽出文本(数据['content'] if 'content' in 数据 else None)
            if 文本!='':
                对话.append(对话项('user',文本,检查点,文本,0))
        elif 种类=='assistant/message':
            文本=会话引用投影工具.抽出文本(事件.数据['message']['content'])
            if 文本!='':
                对话.append(对话项('assistant',文本,False,文本,0))
        elif 种类=='system/message' or 种类=='developer/message' or 种类=='tool/result':
            pass#引用快照不纳入
        else:
            raise ValueError('会话引用表面事件类型不认识：'+repr(事件))
    return 对话

def 保留引用会话(快照:dict,标签:str,最大字节:int)->引用保留|None:
    '把一份投影快照装进精确的已渲染 JSON 对象字节上限。装得下则返回数据与统计；固定数据仍装不下时为 None'
    原始=投影会话对话(快照)
    保留=list(原始)
    省略消息=0
    丢掉省略字节=0
    def 组装引用数据()->dict:
        '组装面向模型的引用会话数据'
        会话=快照['session']
        return {
            'sessionId':会话['id'],
            'label':标签,
            'cwd':会话['cwd'] if 'cwd' in 会话 else None,
            'capturedThroughSeq':快照['capturedThroughSeq'],
            'conversation':[{'role':对话项.角色,'text':对话项.文本} for 对话项 in 保留],
        }
    def 计算序列化尺寸()->int:
        '当前序列化对象的 UTF-8 字节'
        return utf8字节数(会话引用序列化工具.序列化标签安全JSON(组装引用数据()))
    完整数据=组装引用数据()
    #先丢掉非检查点、且不是最新的整条消息
    while 计算序列化尺寸()>最大字节:
        最新下标=len(保留)-1
        丢弃下标=-1
        for 下标,对话项 in enumerate(保留):
            if (not 对话项.检查点) and 下标!=最新下标:
                丢弃下标=下标
                break
        if 丢弃下标<0:
            break
        移除=保留.pop(丢弃下标)
        if 移除 is None:#理论上pop总会给出元素
            raise 会话引用读取失败('session-reference 保留逻辑选中了一条不存在的消息')
        省略消息+=1
        丢掉省略字节+=utf8字节数(移除.原文)
    #整条丢完仍超预算，就截当前最长的那条
    while 计算序列化尺寸()>最大字节:
        最长下标=-1
        最长字节=0
        for 下标,对话项 in enumerate(保留):
            当前字节=utf8字节数(对话项.文本)
            if 当前字节>最长字节:
                最长字节=当前字节
                最长下标=下标
        if 最长下标<0 or 最长字节==0:
            return None
        溢出=计算序列化尺寸()-最大字节
        目标=max(0,最长字节-溢出)
        对话项=保留[最长下标]
        if 对话项 is None:#理论上下标有效
            raise 会话引用读取失败('session-reference 保留逻辑选中了一条不存在的最长消息')
        缩短=附着通知截断(对话项.原文,目标)
        if 缩短.文本==保留[最长下标].文本:
            return None
        保留[最长下标]=替换(对话项,文本=缩短.文本,省略字节=缩短.省略字节)
    含压缩=any(对话项.检查点 for 对话项 in 原始)
    截断省略字节=sum(对话项.省略字节 for 对话项 in 保留)
    省略字节=截断省略字节+丢掉省略字节
    return 引用保留(
        组装引用数据(),
        完整数据,
        {
            'compacted':含压缩,
            'originalMessages':len(原始),
            'retainedMessages':len(保留),
            'omittedMessages':省略消息,
            'omittedBytes':省略字节,
            'truncated':省略消息>0 or 省略字节>0,
        },
    )

class 会话引用投影工具:
    '围绕引用投影里文本块抽取的操作'

    @staticmethod
    def 抽出文本(内容:object)->str:
        '抽出文本块并换行拼接；非文本块丢掉'
        if 内容 is None:
            return ''
        段列表=[]
        for 内容块 in 内容:
            if 内容块['type']=='text' and 'text' in 内容块 and isinstance(内容块['text'],str):
                段列表.append(内容块['text'])
        return '\n'.join(段列表)

def 附着通知截断(文本:str,最大输出字节:int)->截断文本:
    '头尾截断并附省略通知'
    if utf8字节数(文本)<=最大输出字节:
        return 截断文本(文本,0)
    下界=0
    上界=最大输出字节
    最佳=截断文本('',utf8字节数(文本))
    #二分头尾保留字节，通知拼上后仍须装进预算
    while 下界<=上界:
        保留字节=(下界+上界)//2
        头字节=math.ceil(保留字节/2)
        尾字节=保留字节//2
        保留器=文本保留器(前缀字节=头字节,后缀字节=尾字节)
        保留器 << 文本
        结果=保留器.收尾()
        省略量=结果.省略
        if 省略量.种类!='exact':
            raise 会话引用读取失败('session-reference 保留逻辑没有报告精确的省略字节数')
        省略=省略量.计数
        候选=结果.文本+'\n[… omitted '+str(省略)+' UTF-8 bytes …]'
        if utf8字节数(候选)<=最大输出字节:
            最佳=截断文本(候选,省略)
            下界=保留字节+1
        else:
            上界=保留字节-1
    return 最佳

引用会话数据字段=('sessionId','label','cwd','capturedThroughSeq','conversation')
引用保留统计字段=('compacted','originalMessages','retainedMessages','omittedMessages','omittedBytes','truncated')
