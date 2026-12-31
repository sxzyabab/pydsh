'浏览器命令与桌面适配器共享的物理键协议；不含 DOM 或运行时状态'
from __future__ import annotations
lazy import re
lazy from .异常 import 快捷键错误

__all__=[
    '键名表','修饰键序','规范化绑定','绑定键','呈现绑定','Web绑定是否准入',
]

#键帽展示名；线协议 code 原样作键
键名表=frozendict({
    'Slash':'/','Comma':',','Period':'.','Backslash':'\\','Backquote':'`','Minus':'-','Equal':'=',
    'BracketLeft':'[','BracketRight':']','Semicolon':';','Quote':"'",'Enter':'Enter',
    'Escape':'Esc','Space':'Space','Tab':'Tab','Backspace':'Backspace','Delete':'Delete',
    'ArrowUp':'↑','ArrowDown':'↓','ArrowLeft':'←','ArrowRight':'→',
})
修饰键序=('control','alt','shift','meta')#规范化修饰键顺序即键帽顺序
物理码模式=re.compile(r'^(Key[A-Z]|Digit[0-9]|F([1-9]|1[0-9]|2[0-4]))$')#字母数字功能键

def 规范化绑定(绑定:dict,平台:str)->dict:
    '展开逻辑修饰键、去重并校验物理码；不支持的码在注册时抛错'
    #收集一或两个物理码并按字典序
    码表=[绑定['code']]
    if 绑定.get('secondCode') is not None:
        码表.append(绑定['secondCode'])
    码表.sort()
    for 码 in 码表:
        if 物理码模式.match(码) is None and 码 not in 键名表:
            raise 快捷键错误('不支持的快捷键键码：'+码)
    if len(码表)==2 and 码表[0]==码表[1]:
        raise 快捷键错误('快捷键的按键不能重复')
    #展开 primary 并去重
    修饰集合=set()
    for 值 in 绑定['modifiers']:
        if 值=='primary':
            修饰集合.add('meta' if 平台=='macos' else 'control')
        else:
            修饰集合.add(值)
    结果={'code':码表[0],'modifiers':[项 for 项 in 修饰键序 if 项 in 修饰集合]}
    if len(码表)==2:
        结果['secondCode']=码表[1]
    return 结果

def 绑定键(绑定:dict)->str:
    '由规范化绑定生成精确匹配索引，同时用于匹配与冲突检测'
    if 绑定.get('secondCode') is None:
        码表=[绑定['code']]
    else:
        码表=sorted([绑定['code'],绑定['secondCode']])
    return '+'.join(list(绑定['modifiers'])+码表)

def 呈现绑定(绑定:dict|None,平台:str)->dict:
    '格式化键帽与 ARIA；Windows 用加号分隔修饰键，和弦键仍相邻'
    if 绑定 is None:
        return {'keys':[],'aria':None}
    #主键展示
    主码=绑定['code']
    键帽=键名表[主码] if 主码 in 键名表 else re.sub(r'^(Key|Digit)','',主码)
    if 平台=='macos':
        符号={'control':'⌃','alt':'⌥','shift':'⇧','meta':'⌘'}
    else:
        符号={'control':'Ctrl','alt':'Alt','shift':'Shift','meta':'Meta'}
    aria名={'control':'Control','alt':'Alt','shift':'Shift','meta':'Meta'}
    if 主码=='Space':
        aria键='Space'
    elif 主码=='Escape':
        aria键='Escape'
    elif 主码.startswith('Arrow'):
        aria键=主码
    else:
        aria键=键帽
    #次键展示
    次表=[]
    次码=绑定.get('secondCode')
    if 次码 is not None:
        次帽=键名表[次码] if 次码 in 键名表 else re.sub(r'^(Key|Digit)','',次码)
        次表=[次帽]
    键列=[符号[项] for 项 in 绑定['modifiers']]+[键帽]
    if 平台=='windows':
        展平=[]
        for 下标,标签 in enumerate(键列):
            if 下标==0:
                展平.append(标签)
            else:
                展平.append('+')
                展平.append(标签)
        可见=展平+次表
    else:
        可见=键列+次表
    if 次码 is None:
        aria='+'.join([aria名[项] for 项 in 绑定['modifiers']]+[aria键])
    else:
        aria=None#双键和弦没有 ARIA 键名
    return {'keys':可见,'aria':aria}

def Web绑定是否准入(绑定:dict,平台:str)->bool:
    '检查 Web 组合：Windows/macOS 另放行任意三或四修饰键；Linux 保留受限集合'
    if 绑定.get('secondCode') is not None:
        return False
    if 平台=='windows' or 平台=='macos':
        if len(绑定['modifiers'])>=3:
            return True
        主修饰='meta' if 平台=='macos' else 'control'
        if len(绑定['modifiers'])==1:
            唯一=绑定['modifiers'][0]
            if 绑定['code'] in ('Comma','Backslash') and 唯一==主修饰:
                return True
            if 绑定['code']=='Backquote' and 唯一=='control':
                return True
        if len(绑定['modifiers'])==2 and 主修饰 in 绑定['modifiers']:
            if 'alt' in 绑定['modifiers'] or 'shift' in 绑定['modifiers']:
                return True
    #Linux 与兜底：固定白名单
    for 候选 in (
        {'code':'Slash','modifiers':['primary']},
        {'code':'Comma','modifiers':['primary','shift']},
        {'code':'Period','modifiers':['primary','shift']},
    ):
        if 绑定键(绑定)==绑定键(规范化绑定(候选,平台)):
            return True
    return False
