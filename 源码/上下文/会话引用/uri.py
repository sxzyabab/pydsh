'规范会话 URI 与行内提及编码。提及是带标签的 @[标签](dsh-session:...) ，裸资源只有方案和载荷'
from __future__ import annotations
lazy import json,re
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 字节转base64url,base64url转字节
lazy from ...内核.会话 import 会话标识
lazy from .异常 import 会话引用错误,会话引用非法

会话引用方案='dsh-session:'
载荷字符=re.compile(r'^[A-Za-z0-9_-]+\Z',re.ASCII)
提及模式=re.compile(r'@\[((?:\\.|[^\\\]])*)\]\((dsh-session:[^\s)]*)\)|(dsh-session:[A-Za-z0-9_-]+)')

@数据类(frozen=True)
class 会话引用条目:
    '一条已解析的会话引用'
    会话标识:str
    标签:str

@数据类(frozen=True)
class 引用解析:
    '一段文本抽出引用后的渲染结果'
    文本:str
    引用:list

class 会话引用uri工具:
    '围绕规范会话 URI 编码与非法引用构造的操作'

    @staticmethod
    def 编码会话引用URI(会话号:str)->str:
        '把任意会话 id 字符串编码为无损的规范 URI'
        载荷=字节转base64url(json.dumps(会话号,ensure_ascii=False).encode('utf-8'))
        return 会话引用方案+载荷

    @staticmethod
    def 构造非法引用(统一资源:str)->会话引用非法:
        '非法 URI。调用方用 raise from 接上解码失败的原因'
        return 会话引用非法('非法的会话引用 URI '+json.dumps(统一资源,ensure_ascii=False))

def 解码会话引用URI(统一资源:str)->str:
    '解码并规范化一条会话引用 URI'
    if not 统一资源.startswith(会话引用方案):
        raise 会话引用uri工具.构造非法引用(统一资源)
    载荷=统一资源[len(会话引用方案):]
    if not 载荷字符.match(载荷):
        raise 会话引用uri工具.构造非法引用(统一资源)
    try:
        解析=json.loads(base64url转字节(载荷).decode('utf-8'))
        if not isinstance(解析,str):
            raise TypeError('解码出的会话 id 不是字符串')
        会话号=会话标识(解析)
        #再编码必须和原文一致，否则不是规范形
        if 会话引用uri工具.编码会话引用URI(会话号)!=统一资源:
            raise TypeError('URI 不是规范形')
        return 会话号
    except 会话引用错误:
        raise
    except (ValueError,TypeError,UnicodeDecodeError) as 错误:
        raise 会话引用uri工具.构造非法引用(统一资源) from 错误

def 格式化会话引用提及(引用:会话引用条目)->str:
    '渲染携带规范 URI 的宿主中立 Markdown 提及'
    标签=转义标签(引用.标签 if 引用.标签 is not None else 引用.会话标识)
    return '@['+标签+']('+会话引用uri工具.编码会话引用URI(引用.会话标识)+')'

def 解析会话引用文本(文本:str)->引用解析:
    '从一段文本抽出 Markdown 提及与裸规范 URI。显式 Markdown 提及在 URI 畸形时失败。裸文本仅当载荷非空且呈 base64url 形态才当作引用，若该候选不是规范形仍失败'
    引用列表=[]
    def 替换匹配(匹配:object)->str:
        '替换回调：解码 URI、记下引用、返回可读 @标签'
        原始标签=匹配.group(1)
        标记统一资源=匹配.group(2)
        裸统一资源=匹配.group(3)
        统一资源=标记统一资源 if 标记统一资源 is not None else 裸统一资源
        if 统一资源 is None:
            raise 会话引用非法('会话参引 URI 缺失')
        会话号=解码会话引用URI(统一资源)
        标签=会话号 if 原始标签 is None else 还原标签(原始标签)
        引用列表.append(会话引用条目(会话号,标签))
        return '@'+标签
    渲染=提及模式.sub(替换匹配,文本)
    return 引用解析(渲染,引用列表)

def 转义标签(标签:str)->str:
    '转义提及标签里的反斜杠与右方括号'
    def 替换一处(匹配:object)->str:
        '给命中字符加反斜杠'
        return '\\'+匹配.group(0)
    return re.sub(r'[\\\]]',替换一处,标签)

def 还原标签(标签:str)->str:
    '还原提及标签转义'
    return re.sub(r'\\(.)',r'\1',标签)

