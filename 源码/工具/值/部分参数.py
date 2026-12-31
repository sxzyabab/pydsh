'流式工具参数的惰性视图。按需扫描顶层字段，读过的答案在刷新时比对变化'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import math

__all__=['部分参数','空']

简单转义={
    '"':'"','\\':'\\','/':'/','b':'\b','f':'\f','n':'\n','r':'\r','t':'\t',
}
十六进制字符=frozenset('0123456789abcdefABCDEF')
空白字符=frozenset(' \n\r\t')
_未解析=sentinel('_未解析')#字段的解析缓存还没建过


class 参数文本工具:
    '参数文本里 JSON 字面量的纯操作：转义引号判定、控制符检查、字符串正文解码与键列刻度'

    @staticmethod
    def 是转义引号(文:str,位:int)->bool:
        '这个引号前面是不是奇数个反斜杠'
        下标=位-1
        斜=0
        while 下标>=0 and 文[下标]=='\\':
            斜=斜+1
            下标=下标-1
        return 斜%2==1

    @staticmethod
    def 有控制符(段:str)->bool:
        '段里有没有 JSON 字符串不许直接出现的控制字符'
        for 字 in 段:
            if 字<' ':
                return True
        return False

    @staticmethod
    def 解串(源:str,可续:bool=False)->tuple:
        '''解一段 JSON 字符串正文，返回 (文本, 是否非法)。

        转义坏掉时保留能解的前缀。可续为真表示字符串还没闭合，
        结尾处未完成的转义或代理对不能算坏，等下一段补上再重解。
        代理对合并成一个字符；落单的代理项换成替换符，
        因为 Python 字符串带落单代理项就无法编成 UTF-8，这种输入本身也不是合法 JSON。
        '''
        出=[]
        下标=0
        长度=len(源)
        while 下标<长度:
            字=源[下标]
            if 字<' ':#JSON 字符串不许直接出现控制字符
                return ''.join(出),True
            if 字!='\\':
                出.append(字)
                下标=下标+1
                continue

            # 简单转义表之外只认 u，半截序列在可续时留下
            if 下标+1>=长度:#悬空反斜杠
                return ''.join(出),not 可续
            转义=源[下标+1]
            if 转义 in 简单转义:
                出.append(简单转义[转义])
                下标=下标+2
                continue
            if 转义!='u':
                return ''.join(出),True
            十六位=源[下标+2:下标+6]
            if len(十六位)<4 and 可续:#十六进制还没到齐
                return ''.join(出),False
            if len(十六位)<4 or any(字 not in 十六进制字符 for 字 in 十六位):
                return ''.join(出),True
            码点=int(十六位,16)
            if 0xD800<=码点<=0xDBFF and 下标+12<=长度 and 源[下标+6:下标+8]=='\\u':
                低位文=源[下标+8:下标+12]
                if all(字 in 十六进制字符 for 字 in 低位文):
                    低位=int(低位文,16)
                    if 0xDC00<=低位<=0xDFFF:
                        出.append(chr(0x10000+((码点-0xD800)<<10)+(低位-0xDC00)))
                        下标=下标+12
                        continue
            if 0xD800<=码点<=0xDFFF:
                if 可续:#代理对可能跨下一段，等补齐再解
                    return ''.join(出),False
                出.append('\ufffd')
            else:
                出.append(chr(码点))
            下标=下标+6
        return ''.join(出),False

    @staticmethod
    def 取长(值:list)->int:
        '键列的比对刻度：只看有几个键'
        return len(值)


class _字段:
    '一个顶层字段在文本里的范围。字符串的范围不含引号，其余含自己的括号'
    def __init__(自身,种类:str,开始:int):
        '种类只有 串 和 值；结束为 -1 表示还没闭合'
        自身.种类=种类
        自身.开始=开始
        自身.结束=-1
        自身.非法=False
        自身.缓存=_未解析#串存 (源长, 解出的文本)，值存 (源长, 解析结果)


class _读记录:
    '一条答过的读法。记住上次的答案，供刷新比对'
    def __init__(自身,答案:可调用,上次:object,完成:bool):
        自身.答案=答案
        自身.上次=上次
        自身.完成=完成


class 部分参数:
    '''一段还在增长的工具参数文本，或一份已解析的参数对象。

    文本视图按需扫描顶层字段：追加只存文本，解析发生在第一次读或刷新时。
    读法分三类：结构（键列、有、完成）、字符串（长度、前缀、全文）、非字符串值。
    每个读法都记下自己的答案，刷新只报告答案变没变，界面据此决定要不要重画。
    字符串长度按码点计，非 BMP 字符算一个，与页面上看到的字符数一致。
    '''

    def __init__(自身):
        '建一份空的可追加视图'
        自身._块=[]
        自身._文本=None
        自身._长=0
        自身._对象=None#非空时这份视图看的是已解析对象
        自身._封=False
        自身._扫到=0
        自身._模式='root'
        自身._键=''
        自身._键起=0
        自身._当前=None
        自身._嵌套栈=[]
        自身._嵌套在串=False
        自身._字段表={}
        自身._序=[]
        自身._有非法值=False
        自身._读表={}

    @classmethod
    def 从文本(类,文本:object)->部分参数:
        '看一段已结束的参数文本。有人读之前不扫描'
        视图=类()
        视图.追加('' if 文本 is None else str(文本))
        视图._封=True
        return 视图

    @classmethod
    def 从对象(类,值:object)->部分参数:
        '看一份已解析的参数对象。非对象载荷没有字段'
        视图=类()
        视图._对象=值 if isinstance(值,dict) else {}
        视图._封=True
        return 视图

    @property
    def 已封(自身)->bool:
        '这份视图还接不接受追加'
        return 自身._封

    @property
    def 非法(自身)->bool:
        '索引或正文读取发现过坏 JSON。没读过的值内容不校验'
        自身._扫描()
        return 自身._模式=='非法' or 自身._有非法值

    ################################ 输入 ################################

    def 追加(自身,段:object):
        '接受下一段参数文本。已封的视图不接受追加'
        if 自身._封:
            raise ValueError('部分参数：已封的视图不能再追加')
        if not isinstance(段,str):
            raise TypeError('部分参数：追加的必须是文本')
        if 段=='':
            return
        自身._块.append(段)
        自身._长=自身._长+len(段)
        自身._文本=None

    def 落定(自身,文本:object)->部分参数:
        '用最终文本收敛。逐块前缀都对得上就保留已扫状态，否则换一份新视图'
        if 文本 is None:
            文本=''
        elif not isinstance(文本,str):
            文本=str(文本)
        if 自身._对象 is not None or len(文本)!=自身._长:
            return 部分参数.从文本(文本)
        偏=0
        for 块 in 自身._块:
            if not 文本.startswith(块,偏):
                return 部分参数.从文本(文本)
            偏=偏+len(块)
        自身._块=[文本] if 文本!='' else []
        自身._文本=文本
        自身._封=True
        return 自身

    def 刷新(自身)->bool:
        '重读答过的读法，返回有没有答案变了。没读过的视图保持不扫描'
        if len(自身._读表)==0:
            return False
        自身._扫描()
        变=False
        有完成=False
        for 记录 in 自身._读表.values():
            if 记录.完成:
                有完成=True
                continue
            变=自身._比(记录) or 变
        #正文读取可能发现错误，那会改变完成性问题的答案，所以第二轮再问一次
        if 有完成:
            for 记录 in 自身._读表.values():
                if 记录.完成:
                    变=自身._比(记录) or 变
        if 自身._封:
            自身._读表.clear()
        return 变

    ################################ 读 ################################

    def 已关闭(自身)->bool:
        '外层对象闭合、索引失败或已封，都算不会再有新字段'
        return 自身._记('关闭', '',自身._关闭现在)

    def 键列(自身)->list:
        '已出现的顶层键，按第一次出现的顺序'
        return 自身._记('键列', '',自身._键列现在,参数文本工具.取长)

    def 有(自身,键:str)->bool:
        '某个顶层字段是否已经出现'
        return 自身._记('有', 键,自身._有现在(键))

    def 完成(自身,键:str)->bool:
        '某个字段的结束符是否已经到达。不校验内容'
        return 自身._记('完成', 键,自身._完成现在(键))

    def 串长度(自身,键:str,步:int=1,偏移:int=0)->int|None:
        '字符串字段至今的码点长度。缺席或不是字符串时是 None'
        步值=max(1,math.floor(步))
        偏移值=偏移

        def 读()->int|None:
            '取这一轮的长度'
            return 自身._串长(键)

        def 比较(长度:int|None)->int|None:
            '按步与偏移折成刻度'
            if 长度 is None:
                return None
            return math.ceil((长度+偏移值)/步值)

        return 自身._记('长度:'+str(步值)+':'+str(偏移值), 键,读,比较)

    def 串超限(自身,键:str,上限:int)->bool:
        '字符串是否已经超过给定的码点上限。缺席或不是字符串时是假'
        上限值=max(0,math.floor(上限))

        def 读()->bool:
            '按当前长度判断'
            长度=自身._串长(键)
            return (长度 if 长度 is not None else 0)>上限值

        return 自身._记('超限:'+str(上限值), 键,读)

    def 文本(自身,键:str)->str|None:
        '字符串字段至今解出的文本。缺席或不是字符串时是 None'
        return 自身._记('文本', 键,自身._文本现在(键))

    def 文本前缀(自身,键:str,上限:int)->str|None:
        '字符串字段的前若干码点。上限至少按 1 算'
        上限值=max(1,math.floor(上限))

        def 读()->str|None:
            '取解码后的前缀'
            解=自身._文本现在(键)()
            if 解 is None:
                return None
            return 解[:上限值]

        return 自身._记('前缀:'+str(上限值), 键,读)

    def 值(自身,键:str)->object|None:
        '已闭合的非字符串字段的解析结果。没闭合、缺席或是字符串时是 None'
        return 自身._记('值', 键,自身._值现在(键))

    ################################ 读的实现 ################################

    def _关闭现在(自身)->bool:
        '密封、闭合或坏文本都算关闭'
        return 自身._封 or 自身._模式 in ('结束','非法')

    def _键列现在(自身)->list:
        '对象视图读字典的键，文本视图读已扫描出的顺序'
        if 自身._对象 is not None:
            return list(自身._对象.keys())
        return list(自身._序)

    def _有现在(自身,键:str)->bool:
        '对象视图查键，文本视图查已开出的字段'
        if 自身._对象 is not None:
            return 键 in 自身._对象
        return 键 in 自身._字段表

    def _完成现在(自身,键:str)->bool:
        '对象视图查键，文本视图查结束符与已知的坏内容'
        if 自身._对象 is not None:
            return 键 in 自身._对象
        字段值=自身._字段表.get(键)
        if 字段值 is None or 字段值.结束<0:
            return False
        return not 字段值.非法

    def _串长(自身,键:str)->int|None:
        '解出的文本长度。缺席或不是字符串时是 None'
        解=自身._文本现在(键)()
        if 解 is None:
            return None
        return len(解)

    def _文本现在(自身,键:str)->可调用:
        '造一个读这段字符串全文的闭包，读时再解码'
        if 自身._对象 is not None:
            def 读对象()->str|None:
                '对象视图里的字符串字段'
                值=自身._对象[键] if 键 in 自身._对象 else None
                return 值 if isinstance(值,str) else None
            return 读对象

        def 读文本()->str|None:
            '文本视图里的字符串字段'
            字段值=自身._字段表.get(键)
            if 字段值 is None or 字段值.种类!='串':
                return None
            return 自身._解字段(字段值)
        return 读文本

    def _值现在(自身,键:str)->可调用:
        '造一个读非字符串字段解析结果的闭包'
        if 自身._对象 is not None:
            def 读对象()->object|None:
                '对象视图里的非字符串字段'
                if 键 not in 自身._对象:
                    return None
                值=自身._对象[键]
                return None if isinstance(值,str) else 值
            return 读对象

        def 读文本()->object|None:
            '文本视图里的嵌入值。没闭合或解析坏就返回 None'
            字段值=自身._字段表.get(键)
            if 字段值 is None or 字段值.种类!='值' or 字段值.结束<0 or 字段值.非法:
                return None
            return 自身._解值(字段值)
        return 读文本

    def _解字段(自身,字段值:_字段)->str:
        '字段至今的已解码文本。按源长缓存，正文增长时重解一次'
        文=自身._取文本()
        止=字段值.结束 if 字段值.结束>=0 else len(文)
        源=文[字段值.开始:止]
        缓存=字段值.缓存
        if 缓存 is not _未解析 and 缓存[0]==len(源):
            return 缓存[1]
        解,非法=参数文本工具.解串(源,字段值.结束<0)
        字段值.缓存=(len(源),解)
        if 非法:
            字段值.非法=True
            自身._有非法值=True
        return 解

    def _解值(自身,字段值:_字段)->object|None:
        '嵌入值的 JSON 解析。解析失败就把这个字段标成非法'
        文=自身._取文本()
        源=文[字段值.开始:字段值.结束]
        缓存=字段值.缓存
        if 缓存 is not _未解析 and 缓存[0]==len(源):
            return 缓存[1]
        try:
            解析=json.loads(源)
        except ValueError:
            字段值.非法=True
            自身._有非法值=True
            字段值.缓存=(len(源),None)
            return None
        字段值.缓存=(len(源),解析)
        return 解析

    def _取文本(自身)->str:
        '已拼好的全文。追加后的第一次读才拼'
        if 自身._文本 is None:
            自身._文本=''.join(自身._块)
        return 自身._文本

    def _记(自身,种:str,键:str,读:可调用,比较:可调用|None=None)->object|None:
        '答一次读法。未封的视图记下来供刷新比对'
        自身._扫描()
        值=读()
        if 自身._封:
            return 值
        标识=(种,键)
        if 标识 in 自身._读表:
            return 值
        if 比较 is None:
            记录=_读记录(读,值,种=='完成')
        else:
            def 比()->object:
                '按调用方的刻度重读'
                return 比较(读())
            记录=_读记录(比,比较(值),种=='完成')
        自身._读表[标识]=记录
        return 值

    def _比(自身,记录:_读记录)->bool:
        '重读一次，和上次的答案比'
        现在=记录.答案()
        if 现在 is 记录.上次 or 现在==记录.上次:
            return False
        记录.上次=现在
        return True

    ################################ 扫描 ################################

    def _扫描(自身):
        '只扫没扫过的部分。字符串与嵌套里的字符串按引号整段跳'
        if 自身._对象 is not None:
            return
        文=自身._取文本()
        长=len(文)
        下标=自身._扫到
        while 下标<长 and 自身._模式!='非法':
            if 自身._模式=='串':
                下一=自身._扫串值(文,下标,长)
            elif 自身._模式=='键':
                下一=自身._扫键名(文,下标,长)
            elif 自身._模式=='嵌套' and 自身._嵌套在串:
                下一=自身._扫嵌套串(文,下标,长)
            else:
                自身._一步(文[下标],下标)
                下一=下标+1
            if 下一 is None:
                下标=长
                break
            下标=下一
        自身._扫到=下标

    def _扫串值(自身,文:str,起:int,长:int)->int|None:
        '跳过一段字符串正文，直到不被转义的引号。没闭合返回 None'
        下标=起
        while True:
            引=文.find('"',下标)
            if 引<0:
                return None
            if 参数文本工具.是转义引号(文,引):
                下标=引+1
                continue
            自身._当前.结束=引
            自身._当前=None
            自身._模式='逗号或结束'
            return 引+1

    def _扫键名(自身,文:str,起:int,长:int)->int|None:
        '跳过一段键名，直到不被转义的引号。没闭合返回 None'
        下标=起
        while True:
            引=文.find('"',下标)
            if 引<0:
                if 参数文本工具.有控制符(文[下标:长]):
                    自身._失败()
                return None
            段=文[下标:引]
            if 参数文本工具.有控制符(段):
                自身._失败()
                return 引
            if 参数文本工具.是转义引号(文,引):
                下标=引+1
                continue
            原文=文[自身._键起:引]
            if '\\' in 原文:
                try:
                    键=json.loads('"'+原文+'"')
                except ValueError:
                    自身._失败()
                    return 引
            else:
                键=原文
            自身._键=str(键)
            自身._模式='冒号'
            return 引+1

    def _扫嵌套串(自身,文:str,起:int,长:int)->int|None:
        '跳过嵌套值里的字符串。没闭合就留在串里等下一段'
        下标=起
        while True:
            引=文.find('"',下标)
            if 引<0:
                return None
            if 参数文本工具.是转义引号(文,引):
                下标=引+1
                continue
            自身._嵌套在串=False
            return 引+1

    def _一步(自身,字:str,位:int):
        '按当前模式处理一个字符'
        模式=自身._模式
        if 模式=='root':
            if 字 in 空白字符:
                return
            if 字=='{':
                自身._模式='键或结束'
                return
            自身._失败()
            return
        if 模式=='键或结束':
            if 字 in 空白字符:
                return
            if 字=='}':
                自身._模式='结束'
                return
            if 字=='"':
                自身._开始键(位)
                return
            自身._失败()
            return
        if 模式=='只要键':
            if 字 in 空白字符:
                return
            if 字=='"':
                自身._开始键(位)
                return
            自身._失败()
            return
        if 模式=='冒号':
            if 字 in 空白字符:
                return
            if 字==':':
                自身._模式='值'
                return
            自身._失败()
            return

        # 字符串正文不进这里；值模式只决定开字段后交给串、嵌套或标量
        if 模式=='值':
            自身._开始值(字,位)
            return
        if 模式=='标量':
            自身._走标量(字,位)
            return
        if 模式=='嵌套':
            自身._走嵌套(字,位)
            return
        if 模式=='逗号或结束':
            if 字 in 空白字符:
                return
            if 字==',':
                自身._模式='只要键'
                return
            if 字=='}':
                自身._模式='结束'
                return
            自身._失败()
            return
        自身._失败()

    def _失败(自身):
        '文本不是合法 JSON 对象，停止扫描'
        自身._模式='非法'
        自身._当前=None

    def _开始键(自身,位:int):
        '进入键名扫描'
        自身._模式='键'
        自身._键起=位+1

    def _开始值(自身,字:str,位:int):
        '进入值扫描。字符串开字段，对象与数组进嵌套，其余按标量走'
        if 字 in 空白字符:
            return
        if 字=='"':
            自身._开字段('串',位+1)
            自身._模式='串'
            return
        if 字 in '},:]':
            自身._失败()
            return
        自身._开字段('值',位)
        if 字 in '{[':
            自身._模式='嵌套'
            自身._嵌套栈=[('}' if 字=='{' else ']')]
            自身._嵌套在串=False
            return
        自身._模式='标量'

    def _开字段(自身,种类:str,开始:int):
        '按当前键记下这个字段。同名键后到的覆盖先生的位置不变'
        键=自身._键
        if 键 not in 自身._字段表:
            自身._序.append(键)
        字段值=_字段(种类,开始)
        自身._字段表[键]=字段值
        自身._当前=字段值

    def _收当前(自身,结束位:int):
        '闭合当前字段'
        自身._当前.结束=结束位
        自身._当前=None

    def _走标量(自身,字:str,位:int):
        '标量一直吃到逗号、右花括号或空白'
        if 字!=',' and 字!='}' and 字 not in 空白字符:
            return
        自身._收当前(位)
        if 字==',':
            自身._模式='只要键'
        elif 字=='}':
            自身._模式='结束'
        else:
            自身._模式='逗号或结束'

    def _走嵌套(自身,字:str,位:int):
        '嵌套里数括号。引号由扫描主循环整段跳过'
        if 字=='"':
            自身._嵌套在串=True
            return
        if 字 in '{[':
            自身._嵌套栈.append('}' if 字=='{' else ']')
            return
        if 字 not in '}]':
            return
        if len(自身._嵌套栈)==0 or 自身._嵌套栈.pop()!=字:
            自身._失败()
            return
        if len(自身._嵌套栈)==0:
            自身._收当前(位+1)
            自身._模式='逗号或结束'


空=部分参数.从对象({})#没有上一份参数时用它
