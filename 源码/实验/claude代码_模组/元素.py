'ui.render 用的 Box、Text、Button，以及校验、序列化和查找'
from __future__ import annotations
from collections.abc import Callable as 可调用
from .值 import 浅冻结副本,消息

__all__=['是界面元素','界面元素','树问题','序列化树','查找全部','渲染文本']

元素印记=object()#构造器打上的私有印记，不在 props 里

def 标量属性(属性:dict)->dict:
    '序列化时只留字符串、数字、布尔。children 和 onPress 另算'
    标量={}
    for 属性名,属性值 in 属性.items():
        if 属性名=='children' or 属性名=='onPress':
            continue
        if isinstance(属性值,bool) or isinstance(属性值,str) or (isinstance(属性值,(int,float)) and not isinstance(属性值,bool)):
            标量[属性名]=属性值
    return 标量

def 造元素(种类:str,属性:dict)->dict:
    '构造一个元素。属性浅冻结，元素本体也冻结'
    return {'type':种类,'props':浅冻结副本(dict(属性)),元素印记:True}#印记不在 props

def 是界面元素(候选:object)->bool:
    '是不是本宿主构造器做出的元素'
    return isinstance(候选,dict) and 候选.get(元素印记) is True

def 界面元素()->dict:
    '一次绘制用的 Box、Text、Button'
    def 盒(属性:dict)->dict:
        'Box'
        return 造元素('Box',属性)
    def 文本(属性:dict)->dict:
        'Text'
        return 造元素('Text',属性)
    def 按钮(属性:dict)->dict:
        'Button'
        return 造元素('Button',属性)
    return {'Box':盒,'Text':文本,'Button':按钮}

def 子节点(节点:object)->list:
    '摊成会画出来的元素和文本。null、false、空字符串什么都不画'
    if 节点 is None or 节点 is False:
        return []
    if isinstance(节点,str):
        if len(节点)==0:
            return []
        return [节点]
    if isinstance(节点,bool):#布尔不是数字文本
        raise TypeError('树节点是布尔，不是元素、文本或它们的列表')
    if isinstance(节点,(int,float)):
        return [str(节点)]
    if 是界面元素(节点):
        return [节点]
    if isinstance(节点,(list,tuple)):
        摊开=[]
        for 成员 in 节点:
            摊开.extend(子节点(成员))
        return 摊开
    raise TypeError('树节点是 '+type(节点).__name__+'，不是元素、文本或它们的列表')

def 树问题(节点:object)->str|None:
    '校验 ui.render 的答案。通过则 None，否则是原因'
    try:
        for 画出的 in 子节点(节点):
            if isinstance(画出的,str):
                continue
            if 画出的['type']=='Button':
                属性=画出的['props']
                if not isinstance(属性.get('label'),str):
                    return 'Button 需要字符串 label'
                按下=属性.get('onPress')
                if 按下 is not None and not callable(按下):
                    return 'Button 的 onPress 必须是函数'
                continue#按钮没有子树
            嵌套=树问题(属性子(画出的))
            if 嵌套 is not None:
                return 嵌套
        return None
    except Exception as 错误:
        return 消息(错误)

def 属性子(元素:dict)->object:
    '元素 props 里的 children，缺席当 None'
    属性=元素['props']
    if 'children' not in 属性:
        return None
    return 属性['children']

def 序列化树(节点:object,收下动作:可调用)->list:
    '校验过的树：标量保留，onPress 换成动作编号'
    结果=[]
    for 画出的 in 子节点(节点):
        if isinstance(画出的,str):
            结果.append(画出的)
            continue
        if 画出的['type']=='Button':
            按下=画出的['props'].get('onPress')
            按钮节点={'type':'Button','props':标量属性(画出的['props']),'children':[]}
            if callable(按下):
                按钮节点['actionId']=收下动作(按下)#宿主持有回调
            结果.append(按钮节点)
            continue
        结果.append({'type':画出的['type'],'props':标量属性(画出的['props']),'children':序列化树(属性子(画出的),收下动作)})
    return 结果

def 节点文本(节点:object)->str:
    '一个节点画出的文本'
    if isinstance(节点,str):
        return 节点
    if 节点['type']=='Button':
        return str(节点['props'].get('label'))
    return ''.join(节点文本(画出的) for 画出的 in 子节点(属性子(节点)))

def 文本命中(期望:object,实际:str)->bool:
    '字符串按子串，正则按测试'
    if isinstance(期望,str):
        return 期望 in 实际
    return 期望.search(实际) is not None

def 查找全部(节点:object,图案:dict)->list:
    '按绘制顺序找出符合图案的元素。空图案匹配每一个元素'
    找到=[]
    def 访问(当前节点:object):
        '看这一个，再走进非按钮的子树'
        if isinstance(当前节点,str):
            return
        种类过=图案.get('type') is None or 当前节点['type']==图案.get('type')
        文本过='text' not in 图案 or 图案.get('text') is None or 文本命中(图案['text'],节点文本(当前节点))
        标签过=True
        if 'label' in 图案 and 图案.get('label') is not None:
            标签过=当前节点['type']=='Button' and 文本命中(图案['label'],str(当前节点['props'].get('label')))
        if 种类过 and 文本过 and 标签过:
            找到.append(当前节点)
        if 当前节点['type']!='Button':#按钮没有子元素
            for 孙节点 in 子节点(属性子(当前节点)):
                访问(孙节点)
    for 画出的 in 子节点(节点):
        访问(画出的)
    return 找到

def 渲染文本(节点:object)->str:
    '树画出的纯文本，顶层节点一行'
    return '\n'.join(节点文本(画出的) for 画出的 in 子节点(节点))
