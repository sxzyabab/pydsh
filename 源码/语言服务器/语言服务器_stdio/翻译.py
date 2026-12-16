'本地宿主的纯协议翻译：服务器能力允许什么，以及如何把其 Location/LocationLink/Hover 载荷归一成 seam 的封闭结果联合'
from ..语言服务器 import 语言服务器协议错误,语言服务器响应畸形


def 获取请求方法(操作):
    '每种 LSP 操作对应的 textDocument/* 请求方法'
    if 操作=='goToDefinition':
        return 'textDocument/definition'
    if 操作=='findReferences':
        return 'textDocument/references'
    if 操作=='goToImplementation':
        return 'textDocument/implementation'
    if 操作=='hover':
        return 'textDocument/hover'
    raise ValueError('语言服务器请求方法不认识：'+repr(操作))

def 获取能力值(能力,操作):
    '每种操作背后的 ServerCapabilities 提供方字段。能力是 LSP 报文 dict'
    if 操作=='goToDefinition':
        return 能力['definitionProvider'] if 'definitionProvider' in 能力 else None
    if 操作=='findReferences':
        return 能力['referencesProvider'] if 'referencesProvider' in 能力 else None
    if 操作=='goToImplementation':
        return 能力['implementationProvider'] if 'implementationProvider' in 能力 else None
    if 操作=='hover':
        return 能力['hoverProvider'] if 'hoverProvider' in 能力 else None
    raise ValueError('语言服务器请求方法不认识：'+repr(操作))

def 支持能力(能力标记):
    '服务器送来 true 或选项对象（不是 false/缺席）时，提供方能力视为存在'
    if 能力标记 is None:
        return False
    if isinstance(能力标记,bool):
        return 能力标记
    return True

def 支持操作(能力,操作):
    '服务器是否宣称支持所请求的操作。能力是 LSP 报文 dict'
    return 支持能力(获取能力值(能力,操作))

def 是打开关闭种类(种类):
    '遗留枚举：Full(1) 或 Incremental(2) 隐含打开/关闭；None(0) 不支持'
    return 种类==1 or 种类==2

def 支持瞬时打开(同步):
    'textDocumentSync 值是否允许本宿主依赖的瞬时 didOpen/didClose。遗留枚举形态对 Full/Incremental 隐含打开/关闭；选项形态要求显式 openClose: true，因为协议把省略的 openClose 默认成 false。同步是 LSP 报文'
    if 同步 is None:
        return False
    if isinstance(同步,bool):#布尔不是遗留枚举
        return False
    if isinstance(同步,(int,float)):
        return 是打开关闭种类(同步)
    if 'openClose' not in 同步:
        return False
    return 同步['openClose'] is True

def 协商位置编码(编码):
    '归一协商出的位置编码。省略时默认 utf-16；任何非 utf-16 值都是本宿主不支持的协议错误'
    if 编码 is None or 编码=='utf-16':
        return 'utf-16'
    raise 语言服务器协议错误('服务器协商了不支持的位置编码 "'+str(编码)+'"；本宿主要求 utf-16')

def 转换范围(范围):
    '把线协议范围转成 seam 范围（结构相同，但重塑为只读映射）。范围是 dict'
    起点=范围['start']
    终点=范围['end']
    return {
        'start':{'line':起点['line'],'character':起点['character']},
        'end':{'line':终点['line'],'character':终点['character']},
    }

def 是协议坐标(坐标值):
    '线坐标是否为有效的非负整数。排除布尔'
    if isinstance(坐标值,bool):#bool 是 int 的子类，不能当坐标
        return False
    return isinstance(坐标值,int) and 坐标值>=0

def 是位置(位置值):
    '结构位置守卫。位置是 dict'
    if isinstance(位置值,dict) is False:
        return False
    if 'line' not in 位置值 or 'character' not in 位置值:
        return False
    return 是协议坐标(位置值['line']) and 是协议坐标(位置值['character'])

def 是范围(范围值):
    '两种位置形态共用的结构范围守卫。范围是 dict'
    if isinstance(范围值,dict) is False:
        return False
    if 'start' not in 范围值 or 'end' not in 范围值:
        return False
    return 是位置(范围值['start']) and 是位置(范围值['end'])

def 是定位链接(记录):
    '记录是否为 LocationLink（有 targetUri + targetSelectionRange）。记录是 dict'
    if 'targetUri' not in 记录 or 'targetSelectionRange' not in 记录:
        return False
    return isinstance(记录['targetUri'],str) and 是范围(记录['targetSelectionRange'])

def 是定位(记录):
    '记录是否为 Location（有字符串 uri + 一段范围）。记录是 dict'
    if 'uri' not in 记录 or 'range' not in 记录:
        return False
    return isinstance(记录['uri'],str) and 是范围(记录['range'])

def 生成畸形响应(消息):
    '为畸形服务器结果载荷创建稳定的结构化错误'
    return 语言服务器响应畸形(消息)

def 归一位置列表(载荷):
    '把导航结果（Location、Location[]、LocationLink[] 或 null）归一成 seam 的位置列表。Location 直接映射；LocationLink 映射 targetUri + targetSelectionRange'
    if 载荷 is None:
        return []
    元素列表=载荷 if isinstance(载荷,list) else [载荷]
    位置列表=[]
    for 元素 in 元素列表:
        if isinstance(元素,dict) is False:
            raise 生成畸形响应('LSP 导航结果含有非对象条目')
        if 是定位链接(元素):
            位置列表.append({'uri':元素['targetUri'],'range':转换范围(元素['targetSelectionRange'])})
        elif 是定位(元素):
            位置列表.append({'uri':元素['uri'],'range':转换范围(元素['range'])})
        else:
            raise 生成畸形响应('LSP 导航结果既不是 Location 也不是 LocationLink')
    return 位置列表

def 渲染带标记字符串(标记值):
    '渲染一个 MarkedString（字符串形态原样；对象形态为带语言标签的围栏代码块）。标记值是 str 或 dict'
    if isinstance(标记值,str):
        return 标记值
    return '```'+str(标记值['language'])+'\n'+str(标记值['value'])+'\n```'

def 是带标记字符串(标记值):
    '标记值是否为 MarkedString 的任一种形态'
    if isinstance(标记值,str):
        return True
    if isinstance(标记值,dict) is False:
        return False
    if 'language' not in 标记值 or 'value' not in 标记值:
        return False
    return isinstance(标记值['language'],str) and isinstance(标记值['value'],str)

def 渲染悬停内容(内容):
    '把三种 Hover.contents 编码渲染成一个字符串（输入是不受信任的线数据）'
    if 内容 is None:
        raise 生成畸形响应('LSP 悬停结果没有 contents')
    if isinstance(内容,str):
        return 内容
    if isinstance(内容,list):
        片段=[]
        for 内容项 in 内容:
            if 是带标记字符串(内容项):
                片段.append(渲染带标记字符串(内容项))
            else:
                raise 生成畸形响应('LSP 悬停 contents 含有畸形的 MarkedString')
        return '\n\n'.join(片段)
    if isinstance(内容,dict) is False:
        raise 生成畸形响应('LSP 悬停 contents 不是 MarkupContent、MarkedString 或数组')
    种类=内容['kind'] if 'kind' in 内容 else None
    #MarkupContent 的 value 就是正文
    if 种类=='markdown' or 种类=='plaintext':
        if 'value' not in 内容 or isinstance(内容['value'],str) is False:
            raise 生成畸形响应('LSP 悬停 MarkupContent 的 value 不是字符串')
        return 内容['value']
    if 'language' in 内容 and 'value' in 内容 and isinstance(内容['language'],str) and isinstance(内容['value'],str):
        return 渲染带标记字符串({'language':内容['language'],'value':内容['value']})
    raise 生成畸形响应('LSP 悬停 contents 不是 MarkupContent、MarkedString 或数组')

def 归一悬停(载荷):
    '把 Hover（或 null）归一成 seam 悬停。MarkupContent 用其 value；字符串 MarkedString 原样；带语言标签的 MarkedString 变成围栏代码块；数组用一个空行拼接各渲染片段。面向模型的工具拥有完整结果上限。载荷是 dict'
    if 载荷 is None:
        return None
    if isinstance(载荷,dict) is False:#字符串不是 Hover 信封
        raise 生成畸形响应('LSP 悬停结果不是对象')
    if 'contents' not in 载荷:
        raise 生成畸形响应('LSP 悬停结果没有 contents')
    内容=渲染悬停内容(载荷['contents'])
    if 内容=='':
        return None
    if 'range' not in 载荷:
        return {'contents':内容}
    范围=载荷['range']
    if 范围 is None:#显式 null 的 range 视为畸形
        raise 生成畸形响应('LSP 悬停结果含有畸形的 range')
    if 是范围(范围) is False:
        raise 生成畸形响应('LSP 悬停结果含有畸形的 range')
    return {'contents':内容,'range':转换范围(范围)}
