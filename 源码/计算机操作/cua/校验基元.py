'JSON 校验基元：问题记录、字段规格、各类型检查器与对象/联合检查'
from __future__ import annotations
import json,math,re
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 严格解码base64

__all__=[
    '标识上限','进程上限','非空白','摘要64','修饰键表','按钮表','悬停路线表','选择种类表','粘贴格式表','图像类型表',
    '校验问题','字段规格','参数错误','协议错误','收到类型','问题','请求问题消息',
    '检查数','数检查器','标识检查','进程检查','点检查','归一化点检查','非负整数检查','滚动检查',
    '任意数检查','非负数检查','正数检查','检查字符串','非空字符串','任意字符串','检查查询',
    '检查布尔','检查可空布尔','检查字面','检查真','检查假','检查枚举','检查修饰键','检查点击次数',
    '检查字符串数组','检查图像64','检查摘要','检查对象','对象结果','检查联合','相对化','要求','字段',
]

标识上限=2**32-1#窗口与像素标识的上界
进程上限=2**31-1
非空白=re.compile(r'\S')
摘要64=re.compile(r'^[a-f0-9]{64}$')
修饰键表=('command','control','option','shift','fn')
按钮表=('left','right','middle')
悬停路线表=('accessibility','system-pointer')
选择种类表=('text','cursor_before','cursor_after')
粘贴格式表=('text','html')
图像类型表=('image/png','image/jpeg','image/webp','image/gif')

@数据类(frozen=True)
class 校验问题:
    '一条校验问题。路径从被校验值的根算起'
    错误码:str
    路径:list
    说明:str
    键表:object=None
    子错误:object=None

@数据类(frozen=True)
class 字段规格:
    '一个字段怎么查、是否必填、期望什么、有没有字面量、能不能空'
    必填:bool
    检查函数:object
    期望说明:str
    字面量:object=None
    可空:bool=False

class 参数错误(Exception):
    '模型操作没通过准入'

    def __init__(自身,消息:str):
        '记下给调用方看的说明'
        super().__init__(消息)
        自身.name='Error'#与普通 Error 同一身份
        自身.message=消息

class 协议错误(Exception):
    '原生结果没通过校验'

    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.message=消息

def 收到类型(输入值:object)->str:
    '给校验说明用的输入类别名'
    if 输入值 is None:
        return 'null'
    if isinstance(输入值,bool):#布尔不是数字
        return 'boolean'
    if isinstance(输入值,str):
        return 'string'
    if isinstance(输入值,(int,float)):
        if isinstance(输入值,float) and math.isnan(输入值):
            return 'NaN'
        return 'number'
    if isinstance(输入值,list):
        return 'array'
    if isinstance(输入值,dict):
        return 'object'
    return type(输入值).__name__

def 问题(错误码:str,路径:list,消息:str,多余键:object=None,错误:object=None)->校验问题:
    '一条校验问题。路径从被校验值的根算起'
    键=None if 多余键 is None else list(多余键)
    return 校验问题(错误码,list(路径),消息,键,错误)

def 请求问题消息(问题列表:list,父路径:list|None=None)->str:
    '把问题收成字段说明。联合只保留问题最少的那些支'
    if 父路径 is None:
        父路径=[]
    文本=[]
    for 问题项 in 问题列表:
        路径=list(父路径)+list(问题项.路径)
        if 问题项.错误码=='invalid_union':
            各组=问题项.子错误
            最少=min(len(问题组) for 问题组 in 各组)
            片段=[]
            for 问题组 in 各组:
                if len(问题组)==最少:
                    片段.append(请求问题消息(问题组,路径))
            文本.append(' 或 '.join(dict.fromkeys(片段)))
            continue
        字段=路径[1:]#丢掉包裹字段，失败属于参数
        if 问题项.错误码=='unrecognized_keys':
            键文本=', '.join('.'.join([str(路径段) for 路径段 in 字段]+[键名]) for 键名 in 问题项.键表)
            文本.append(键文本+'：这些参数不接受')
            continue
        前缀='.'.join(str(路径段) for 路径段 in 字段)
        if 前缀=='':
            文本.append(问题项.说明)
        else:
            文本.append(前缀+': '+问题项.说明)
    return '; '.join(dict.fromkeys(文本))

def 检查数(输入值:object,路径:list,最小:int|float|None=None,最大:int|float|None=None,整数:bool=False,正:bool=False,非负:bool=False)->list:
    '有限数字。整数不接受小数，布尔不是数字'
    if isinstance(输入值,float) and math.isnan(输入值):
        return [问题('invalid_type',路径,'输入无效：期望 number，收到 NaN')]
    if isinstance(输入值,bool) or not isinstance(输入值,(int,float)):
        return [问题('invalid_type',路径,'输入无效：期望 number，收到 '+收到类型(输入值))]
    if isinstance(输入值,float) and math.isinf(输入值):
        return [问题('invalid_type',路径,'输入无效：期望 number，收到 Infinity')]
    if 整数 and 输入值!=int(输入值):
        return [问题('invalid_type',路径,'输入无效：期望 int，收到 number')]
    if 正 and 输入值<=0:
        return [问题('too_small',路径,'过小：期望 number >0')]
    if 非负 and 输入值<0:
        return [问题('too_small',路径,'过小：期望 number >=0')]
    if 最小 is not None and 输入值<最小:
        return [问题('too_small',路径,'过小：期望 number >='+str(最小))]
    if 最大 is not None and 输入值>最大:
        return [问题('too_big',路径,'过大：期望 number <='+str(最大))]
    return []

def 数检查器(最小:int|float|None=None,最大:int|float|None=None,整数:bool=False,正:bool=False,非负:bool=False)->可调用:
    '做成字段检查函数'
    def 检查(输入值:object,路径:list)->list:
        '按约束检查一个数字'
        return 检查数(输入值,路径,最小=最小,最大=最大,整数=整数,正=正,非负=非负)
    return 检查

标识检查=数检查器(整数=True,正=True,最大=标识上限)
进程检查=数检查器(整数=True,正=True,最大=进程上限)
点检查=数检查器(非负=True)
归一化点检查=数检查器(整数=True,最小=0,最大=999)#窗口宽高的整数千分比
非负整数检查=数检查器(整数=True,非负=True)
滚动检查=数检查器(整数=True,最小=-10,最大=10)
任意数检查=数检查器()
非负数检查=数检查器(非负=True)
正数检查=数检查器(正=True)

def 检查字符串(输入值:object,路径:list,最小长:int|None=None,消息:str|None=None,正则:object=None)->list:
    '字符串长度和模式'
    if not isinstance(输入值,str):
        return [问题('invalid_type',路径,'输入无效：期望 string，收到 '+收到类型(输入值))]
    问题列表=[]
    if 最小长 is not None and len(输入值)<最小长:
        文案=消息 or ('过短：期望 string 至少 '+str(最小长)+' 个字符')
        问题列表.append(问题('too_small',路径,文案))
    if 正则 is not None and 正则.search(输入值) is None:
        问题列表.append(问题('invalid_string',路径,消息 or '字符串无效'))
    return 问题列表

def 非空字符串(输入值:object,路径:list)->list:
    '至少 1 个字符'
    return 检查字符串(输入值,路径,最小长=1)

def 任意字符串(输入值:object,路径:list)->list:
    '任意字符串，允许空串'
    return 检查字符串(输入值,路径)

def 检查查询(输入值:object,路径:list)->list:
    '搜索词不能为空，也不能只有空白'
    return 检查字符串(输入值,路径,最小长=1,消息='期望非空搜索字符串',正则=非空白)

def 检查布尔(输入值:object,路径:list)->list:
    '只接受布尔'
    if not isinstance(输入值,bool):
        return [问题('invalid_type',路径,'输入无效：期望 boolean，收到 '+收到类型(输入值))]
    return []

def 检查可空布尔(输入值:object,路径:list)->list:
    '布尔或空'
    if 输入值 is None:
        return []
    return 检查布尔(输入值,路径)

def 检查字面(期望:object)->可调用:
    '只接受这一个值'
    def 检查(输入值:object,路径:list)->list:
        '比对字面量'
        if 输入值!=期望:
            return [问题('invalid_value',路径,'输入无效：期望 '+json.dumps(期望,ensure_ascii=False))]
        return []
    return 检查

检查真=检查字面(True)
检查假=检查字面(False)

def 检查枚举(允许:tuple)->可调用:
    '只接受列出的值'
    def 检查(输入值:object,路径:list)->list:
        '比对枚举'
        if 输入值 not in 允许:
            展示='|'.join(json.dumps(枚举项,ensure_ascii=False) for 枚举项 in 允许)
            return [问题('invalid_value',路径,'选项无效：期望其中之一 '+展示)]
        return []
    return 检查

def 检查修饰键(输入值:object,路径:list)->list:
    '修饰键数组，每一项都必须是已知键'
    if not isinstance(输入值,list):
        return [问题('invalid_type',路径,'输入无效：期望 array，收到 '+收到类型(输入值))]
    检查项=检查枚举(修饰键表)
    问题列表=[]
    下标=0
    for 修饰项 in 输入值:
        问题列表.extend(检查项(修饰项,路径+[下标]))
        下标+=1
    return 问题列表

def 检查点击次数(输入值:object,路径:list)->list:
    '只接受 1 或 2'
    if 输入值==1 or 输入值==2:
        return []
    return 检查数(输入值,路径,整数=True,最小=1,最大=2)

def 检查字符串数组(输入值:object,路径:list)->list:
    '字符串数组'
    if not isinstance(输入值,list):
        return [问题('invalid_type',路径,'输入无效：期望 array，收到 '+收到类型(输入值))]
    问题列表=[]
    下标=0
    for 文本项 in 输入值:
        问题列表.extend(任意字符串(文本项,路径+[下标]))
        下标+=1
    return 问题列表

def 检查图像64(输入值:object,路径:list)->list:
    '非空且再编码后与原文一致的 base64'
    问题列表=检查字符串(输入值,路径,最小长=1)
    if len(问题列表)>0:
        return 问题列表
    try:
        严格解码base64(输入值)
    except ValueError:
        return [问题('invalid_string',路径,'期望规范的 base64 图像数据')]
    return []

def 检查摘要(输入值:object,路径:list)->list:
    '64 位小写十六进制'
    问题列表=检查字符串(输入值,路径,最小长=1)
    if len(问题列表)>0:
        return 问题列表
    if 摘要64.fullmatch(输入值) is None:
        return [问题('invalid_string',路径,'应用程序标识无效')]
    return []

def 检查对象(输入值:object,路径:list,字段表:dict,严格:bool)->tuple:
    '按字段表校验对象。字面量不符记为矛盾，供联合丢掉错误的支'
    if not isinstance(输入值,dict):
        return [问题('invalid_type',路径,'输入无效：期望 object，收到 '+收到类型(输入值))],True,None
    问题列表=[]
    矛盾=False
    结果={}
    for 字段名,规格 in 字段表.items():
        if 字段名 not in 输入值:
            if 规格.必填:
                问题列表.append(问题('invalid_type',路径+[字段名],'输入无效：期望 '+规格.期望说明+'，收到 undefined'))
            continue
        字段值=输入值[字段名]
        if 字段值 is None and 规格.可空:
            结果[字段名]=None
            continue
        if 规格.字面量 is not None and 字段值!=规格.字面量:
            矛盾=True
        字段问题=规格.检查函数(字段值,路径+[字段名])
        问题列表.extend(字段问题)
        if len(字段问题)==0:
            结果[字段名]=字段值
    if 严格:
        多余=[字段键 for 字段键 in 输入值 if 字段键 not in 字段表]
        if len(多余)>0:
            问题列表.append(问题('unrecognized_keys',路径,'',多余))
    return 问题列表,矛盾,结果

def 对象结果(输入值:object,路径:list,字段表:dict,严格:bool=True)->tuple:
    '单对象。有问题就没有结果'
    问题列表,_矛盾,结果=检查对象(输入值,路径,字段表,严格)
    if len(问题列表)>0:
        return 问题列表,None
    return [],结果

def 检查联合(输入值:object,路径:list,分支列表:list)->tuple:
    '对象联合。字面量对得上的支优先；仍并列时只留问题最少的支'
    记录=[]
    不矛盾=[]
    for 字段表 in 分支列表:
        问题列表,矛盾,结果=检查对象(输入值,路径,字段表,True)
        记录.append((问题列表,矛盾,结果))
        if not 矛盾:
            不矛盾.append((问题列表,结果))
            if len(问题列表)==0:
                return [],结果
    使用=不矛盾 if len(不矛盾)>0 else [(分支项[0],分支项[2]) for 分支项 in 记录]
    最少=min(len(分支项[0]) for 分支项 in 使用)
    候选=[分支项 for 分支项 in 使用 if len(分支项[0])==最少]
    if len(候选)==1:
        return 候选[0][0],None
    相对=[]
    for 分支项 in 候选:
        相对.append(相对化(分支项[0],路径))
    return [问题('invalid_union',路径,'',错误=相对)],None

def 相对化(问题列表:list,前缀:list)->list:
    '去掉联合节点自己的路径，格式化时再加回去'
    结果=[]
    长度=len(前缀)
    for 问题项 in 问题列表:
        路径=list(问题项.路径)
        if 路径[:长度]==list(前缀):
            副本=替换(问题项,路径=路径[长度:])
        else:
            副本=替换(问题项)
        结果.append(副本)
    return 结果

def 要求(问题列表:list,结果:object)->object:
    '有问题就抛，否则返回收下的值'
    if len(问题列表)>0:
        raise 协议错误(请求问题消息(问题列表) or '原生结果无效')
    return 结果

def 字段(检查:可调用,必填:bool=True,期望:str='value',字面:object=None,可空:bool=False)->字段规格:
    '字段规格'
    return 字段规格(必填,检查,期望,字面,可空)
