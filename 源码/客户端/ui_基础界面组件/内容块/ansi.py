'''文本小工具：ANSI 转义解析、代码高亮语法、头尾封顶与数值格式化'''
from __future__ import annotations
lazy import math#向上取整
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ....基础设施.通用工具 import 路径转正斜杠

__all__=[
    'ansi解析器','文本度量工具',
    '代码高亮扩展名',
]

基本色令牌={#anser 基本 rgb → 主题 token
    '0,0,0':'var(--dsw-alias-label-primary)',
    '255,255,255':'var(--dsw-alias-label-primary)',
    '85,85,85':'var(--dsw-alias-label-tertiary)',
    '187,0,0':'var(--dsw-alias-state-error-primary)',
    '255,85,85':'var(--dsw-alias-state-error-secondary)',
    '0,187,0':'var(--dsw-alias-state-success-primary)',
    '0,255,0':'var(--dsw-alias-state-success-secondary)',
    '187,187,0':'var(--dsw-alias-state-warn-primary)',
    '255,255,85':'var(--dsw-alias-state-warn-secondary)',
    '0,0,187':'var(--dsw-alias-state-business-primary)',
    '85,85,255':'var(--dsw-static-blue-400)',
    '0,187,187':'var(--dsw-static-blue-600)',
    '85,255,255':'var(--dsw-static-blue-500)',
}

标准前景={#30-37 / 90-97 → rgb
    '30':'0,0,0','31':'187,0,0','32':'0,187,0','33':'187,187,0',
    '34':'0,0,187','35':'187,0,187','36':'0,187,187','37':'187,187,187',
    '90':'85,85,85','91':'255,85,85','92':'0,255,0','93':'255,255,85',
    '94':'85,85,255','95':'255,85,255','96':'85,255,255','97':'255,255,255',
}

标准背景={#40-47 / 100-107
    '40':'0,0,0','41':'187,0,0','42':'0,187,0','43':'187,187,0',
    '44':'0,0,187','45':'187,0,187','46':'0,187,187','47':'187,187,187',
    '100':'85,85,85','101':'255,85,85','102':'0,255,0','103':'255,255,85',
    '104':'85,85,255','105':'255,85,255','106':'85,255,255','107':'255,255,255',
}

装饰样式={#装饰名 → css
    'bold':{'fontWeight':700},'dim':{'opacity':0.7},
    'italic':{'fontStyle':'italic'},'underline':{'textDecoration':'underline'},
    'strikethrough':{'textDecoration':'line-through'},'hidden':{'visibility':'hidden'},
}

装饰码表={#SGR 码 → 装饰名
    '1':'bold','2':'dim','3':'italic','4':'underline','9':'strikethrough','8':'hidden',
}

属性关闭={'22':('1','2'),'23':('3',),'24':('4',),'25':('5','6'),'27':('7',),'28':('8',),'29':('9',)}
OSC串=re.compile(r'\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?')
非CSI转义=re.compile(r'\x1b(?!\[)[\x20-\x2f]*[\x30-\x7e]?')
惰性控制=re.compile(r'[\x00-\x07\x0b-\x1a\x1c-\x1f\x7f]')#惰性 C0
CSI=re.compile(r'\x1b\[([\x30-\x3f]*)[\x20-\x2f]*([\x40-\x7e])')
需回放=re.compile(r'\r|\x08|\x1b\[[\x30-\x3f]*[\x20-\x2f]*K')#回车/退格/擦行
制表宽=8#制表停


@数据类(frozen=True)
class 样式态:
    '一段 SGR 状态：前景码、背景码与装饰码。解析与回放都只在这上面折'
    前景:str=''
    背景:str=''
    装饰:tuple=()

    def 是默认(自身)->bool:
        '三项都空就是复位态'
        return 自身.前景=='' and 自身.背景=='' and len(自身.装饰)==0

    @staticmethod
    def 码到rgb(码:str,是背景:bool=False)->str|None:
        '标准色表或 38/48 扩展'
        表=标准背景 if 是背景 else 标准前景
        if 码 in 表:
            return 表[码]
        片=码.split(';')
        if len(片)>=3 and 片[1]=='5':#256 色粗映射：用字面灰阶近似
            try:
                数=int(片[2])
            except ValueError:
                return None
            灰=max(0,min(255,数))
            return str(灰)+','+str(灰)+','+str(灰)
        if len(片)>=5 and 片[1]=='2':
            return 片[2]+','+片[3]+','+片[4]
        return None

    def 折(自身,参数:str)->样式态:
        '按一段 SGR 参数折出新状态'
        码列表=['0'] if 参数=='' else 参数.split(';')
        前景=自身.前景
        背景=自身.背景
        装饰=list(自身.装饰)
        索引=0
        #按码改前景、背景或装饰
        while 索引<len(码列表):
            码=str(码列表[索引])
            if 码=='' or 码=='0':
                前景=''
                背景=''
                装饰=[]
                索引+=1
                continue
            if 码 in ('38','48'):
                种=码列表[索引+1] if 索引+1<len(码列表) else ''
                跨=4 if 种=='2' else (2 if 种=='5' else 0)
                值=';'.join(码列表[索引:索引+跨+1])
                if 码=='38':
                    前景=值
                else:
                    背景=值
                索引+=跨+1
                continue
            关=属性关闭.get(码)
            if 关 is not None:
                装饰=[码项 for 码项 in 装饰 if 码项 not in 关]
                索引+=1
                continue
            if 码=='39':
                前景=''
                索引+=1
                continue
            if 码=='49':
                背景=''
                索引+=1
                continue
            if 码 in 标准前景:
                前景=码
                索引+=1
                continue
            if 码 in 标准背景:
                背景=码
                索引+=1
                continue
            if 码 not in 装饰:
                装饰=装饰+[码]
            索引+=1
        return 样式态(前景=前景,背景=背景,装饰=tuple(装饰))

    def 可读样式(自身)->dict|None:
        '这一状态对应的行内样式。无任何可见样式时给 None'
        样式={}
        背景rgb=样式态.码到rgb(自身.背景,True) if 自身.背景 else None
        if 背景rgb is not None:
            样式['backgroundColor']='rgb('+背景rgb+')'
        if 自身.前景:
            前景rgb=样式态.码到rgb(自身.前景,False)
            if 前景rgb is not None:
                字面='rgb('+前景rgb+')'
                if 背景rgb is None:#无背景走 token
                    样式['color']=基本色令牌.get(前景rgb.replace(' ',''),字面)
                else:
                    样式['color']=字面
        for 码 in 自身.装饰:
            名=装饰码表.get(码)
            if 名 is not None:
                样式.update(装饰样式[名])
        return 样式 if 样式 else None

    def 开码(自身)->str:
        '重新打开这一状态的 SGR 串。默认态是空串'
        码=list(自身.装饰)
        if 自身.前景:
            码.append(自身.前景)
        if 自身.背景:
            码.append(自身.背景)
        return '' if not 码 else '\x1b['+';'.join(码)+'m'


默认态=样式态()


@数据类(frozen=True)
class 回放行:
    '回放一行光标序列之后，交给下一行接着用的文本与 SGR 状态'
    文本:str
    续用样式:样式态


@数据类(frozen=True)
class 封顶度量:
    '超出最大行时藏起多少、是否正在头尾切片，以及头尾各留几行'
    隐藏:int
    已封顶:bool
    头行:int
    尾行:int


class ansi解析器:
    'SGR 与光标序列的解析与回放。跨行状态只在 样式态 上折'
    @staticmethod
    def 回放一行(行:str,进入态:样式态)->回放行:
        '处理 \\r / 退格 / 擦行 / 制表，返回这一行的规范文本与续用状态'
        列=[]
        光标=0
        态=进入态
        位=0

        def 清(索引:int,填:str):
            '宽对伙伴一并'
            while len(列)<=索引:
                列.append(None)
            格=列[索引]
            if 格 and 格.get('spacer') and 索引>0:#尾半
                列[索引-1]={'样式':态,'char':填}
            elif 格 and len(格.get('char') or '')>0:#可能宽
                if 索引+1<len(列) and 列[索引+1] and 列[索引+1].get('spacer'):
                    列[索引+1]={'样式':态,'char':填}
            列[索引]={'样式':态,'char':填}

        def 消费(段:str):
            '回车、退格和制表在这段里消化，其余写入列。'
            nonlocal 光标,态
            for 字 in 段:
                if 字=='\r':
                    光标=0
                    continue
                if 字=='\x08':
                    光标=max(0,光标-1)
                    continue
                if 字=='\t':
                    停=光标+制表宽-(光标%制表宽)
                    while 光标<停:
                        while len(列)<=光标:
                            列.append(None)
                        if 列[光标] is None:
                            列[光标]={'样式':态,'char':' '}
                        光标+=1
                    continue
                清(光标,' ')
                while len(列)<=光标:
                    列.append(None)
                列[光标]={'样式':态,'char':字}
                光标+=1

        #CSI 之前的正文先入列，K 擦行，m 才折样式
        for 匹配 in CSI.finditer(行):
            消费(行[位:匹配.start()])
            位=匹配.end()
            参数=匹配.group(1) or ''
            终=匹配.group(2) or ''
            if 终=='K':
                模=(参数.split(';')[0] if 参数 else '')
                if 模=='1':
                    for 序 in range(0,光标+1):
                        清(序,' ')
                elif 模=='2':
                    列[:]=[]
                else:
                    del 列[光标:]
                continue
            if 终!='m':
                continue
            态=态.折(参数)
        消费(行[位:])
        #按格把样式变化写回一条规范行
        出=''
        活=进入态
        for 索引 in range(len(列)):
            格=列[索引] or {'样式':默认态,'char':' '}
            格态=格['样式']
            if 格态!=活:
                if not 活.是默认():
                    出+='\x1b[0m'
                出+=格态.开码()
                活=格态
            if 格.get('spacer'):#尾半
                出+=' '#空格保列
            else:
                出+=格.get('char') or ''
        if 活!=态:
            if not 活.是默认():
                出+='\x1b[0m'
            出+=态.开码()
        return 回放行(文本=出,续用样式=态)

    @staticmethod
    def 应用光标(文本:str)->str:
        '跨行贯穿 SGR'
        回=[]
        态=默认态
        for 原 in 文本.split('\n'):
            行=re.sub(r'\r+$','',原)#剥 CRLF 尾 \\r
            if 需回放.search(行):
                果=ansi解析器.回放一行(行,态)
                回.append(果.文本)
                态=果.续用样式
            else:
                回.append(行)
                for 匹配 in CSI.finditer(行):
                    if 匹配.group(2)=='m':
                        态=态.折(匹配.group(1) or '')
        return '\n'.join(回)

    @staticmethod
    def 净文本(文本:str)->str:
        'OSC/非 CSI/惰性 C0；光标先回放'
        已=OSC串.sub('',文本)
        已=非CSI转义.sub('',已)
        return 惰性控制.sub('',ansi解析器.应用光标(已))

    @staticmethod
    def 解析行(文本:str)->list:
        '至少一行；每行是 {text,style} 片段表。这是跨包读的片段形状，键名保持原样'
        净=ansi解析器.净文本(文本)
        当前=[]
        行列表=[当前]
        态=默认态
        位=0
        for 匹配 in CSI.finditer(净):
            段=净[位:匹配.start()]
            if 段:
                for 片索引,片 in enumerate(段.split('\n')):
                    if 片索引>0:
                        当前=[]
                        行列表.append(当前)
                    if 片!='':
                        当前.append({'text':片,'style':态.可读样式()})
            位=匹配.end()
            if 匹配.group(2)=='m':
                态=态.折(匹配.group(1) or '')
        尾=净[位:]
        if 尾 or not 行列表[0]:
            for 片索引,片 in enumerate(尾.split('\n')):
                if 片索引>0:
                    当前=[]
                    行列表.append(当前)
                if 片!='':
                    当前.append({'text':片,'style':态.可读样式()})
        return 行列表


语言扩展名=frozendict({
    'typescript':('ts','tsx','mts','cts'),
    'javascript':('js','jsx','mjs','cjs'),
    'shellscript':('sh','bash','zsh'),
    'json':('json','jsonc','jsonl','ndjson'),
    'python':('py','pyw','pyi'),
    'ruby':('rb','rake','gemspec'),
    'go':('go',),
    'rust':('rs',),
    'java':('java',),
    'c':('c','h'),
    'cpp':('cc','cpp','cxx','hh','hpp','hxx'),
    'csharp':('cs',),
    'kotlin':('kt','kts'),
    'swift':('swift',),
    'php':('php',),
    'yaml':('yaml','yml'),
    'toml':('toml',),
    'ini':('ini',),
    'markdown':('md','markdown'),
    'mdx':('mdx',),
    'html':('html','htm','xhtml'),
    'css':('css',),
    'scss':('scss',),
    'less':('less',),
    'sql':('sql',),
    'xml':('xml','xsd','xsl','xslt'),
    'lua':('lua',),
})

_扩展语言={}
for 语言,扩展表 in 语言扩展名.items():
    for 扩展 in 扩展表:
        _扩展语言[扩展]=语言

代码高亮扩展名=tuple(_扩展语言.keys())

_后缀=re.compile(r'\.([^./]+)\Z',re.ASCII)


class 文本度量工具:
    '行数封顶、字节数与相对时间的换算'
    @staticmethod
    def 路径语言(路径:str)->str|None:
        '按文件名后缀选共享语法；未登记则 None'
        命中=_后缀.search(路径转正斜杠(路径))
        if 命中 is None:
            return None
        return _扩展语言.get(命中.group(1).lower())

    @staticmethod
    def 头尾封顶(总数:int,最大行数:int,已展开:bool)->封顶度量:
        '按列表总行数、封顶行数以及是否展开，计算头/尾封顶度量'
        隐藏=总数-最大行数
        头行=math.ceil(最大行数/2)
        return 封顶度量(隐藏=隐藏,已封顶=隐藏>0 and (not 已展开),
            头行=头行,尾行=最大行数-头行)

    @staticmethod
    def 文件大小文本(字节:int)->str:
        '紧凑字节数：不足 1024 用 B，否则 KB、MB、GB。不足 10 个单位保留一位小数'
        if 字节<1024:
            return str(字节)+'B'
        千=字节/1024
        if 千<1024:
            if 千<10:
                return format(千,'.1f')+'KB'
            return str(round(千))+'KB'
        兆=千/1024
        if 兆<1024:
            if 兆<10:
                return format(兆,'.1f')+'MB'
            return str(round(兆))+'MB'
        吉=兆/1024
        if 吉<10:
            return format(吉,'.1f')+'GB'
        return str(round(吉))+'GB'

    @staticmethod
    def 相对时间(时刻:int|float,现在:int|float)->dict:
        '把两个毫秒时间戳收成 now、minutes、hours、days、months、years。文字由调用方自己译'
        分=60000
        时=3600000
        日=86400000
        差=现在-时刻
        if 差<0:
            差=0
        if 差<分:
            return {'unit':'now','n':0}
        if 差<时:
            return {'unit':'minutes','n':差//分}
        if 差<日:
            return {'unit':'hours','n':差//时}
        if 差<30*日:
            return {'unit':'days','n':差//日}
        if 差<365*日:
            return {'unit':'months','n':差//(30*日)}
        return {'unit':'years','n':差//(365*日)}

