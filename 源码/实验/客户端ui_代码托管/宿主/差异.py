'把 Git 统一差异收成面板用的文件与块，并把未跟踪文件表示成新增'
from __future__ import annotations
lazy import re

__all__=['解析差异','表示未跟踪文件','解码文本','解析行数统计']

空路径='/dev/null'
二进制探测字节=8000
块头=re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')


def 解码文本(内容:bytes)->str|None:
    '前 8000 字节没有 NUL，且全文是 UTF-8，才当文本。否则 None'
    探测=内容[:二进制探测字节]
    if 0 in 探测:
        return None
    try:
        return 内容.decode('utf-8')
    except UnicodeDecodeError:
        return None


def 表示未跟踪文件(路径:str,内容:bytes)->dict:
    '整文件作为新增。空文件没有块。不是文本则标二进制且没有块'
    文件={
        'path':路径,'previousPath':None,'status':'added','binary':False,'oversized':False,
        'untracked':True,'additions':0,'deletions':0,'hunks':[],
    }
    文本=解码文本(内容)
    if 文本 is None:
        文件['binary']=True
        return 文件
    if len(文本)==0:
        return 文件
    拆开的行=文本.split('\n')
    有结尾=拆开的行[-1]==''
    if 有结尾:
        拆开的行.pop()
    补丁行=['+'+行文本 for 行文本 in 拆开的行]
    if not 有结尾:
        补丁行.append('\\ No newline at end of file')
    文件['additions']=len(拆开的行)
    文件['hunks']=[{
        'oldStart':1,'oldLines':0,'newStart':1,'newLines':len(拆开的行),'lines':补丁行,
    }]
    return 文件


def 解析行数统计(输出:str)->list:
    '解析 numstat -z。重命名是空路径后跟旧路径和新路径，截断则停'
    字段=输出.split('\0')
    文件=[]
    跳过=0
    下标=0
    #先跳过重命名多出来的路径段，再读这一条统计
    while 下标<len(字段):
        记录=字段[下标]
        if 跳过>0:
            跳过=跳过-1
            下标=下标+1
            continue
        if len(记录)==0:
            下标=下标+1
            continue
        统计段=记录.split('\t',2)
        新增=统计段[0] if len(统计段)>0 else ''
        删除=统计段[1] if len(统计段)>1 else ''
        路径=记录[len(新增)+len(删除)+2:]
        if len(路径)==0:
            if 下标+2>=len(字段):
                break
            路径=字段[下标+2]
            跳过=2
        二进制=新增=='-'
        文件.append({
            'path':路径,
            'additions':0 if 二进制 else int(新增),
            'deletions':0 if 二进制 else int(删除),
            'binary':二进制,
        })
        下标=下标+1
    return 文件


def 解析差异(补丁:str)->list:
    '按 Git 统一差异的节拆成文件'
    if 补丁=='':
        return []
    差异行表=补丁.split('\n')
    if len(差异行表)>0 and 差异行表[-1]=='':
        差异行表.pop()
    节表=[]
    当前=None

    def 开节()->dict:
        '新的一节'
        return {
            '旧':None,'新':None,'旧来自头':False,'新来自头':False,
            '创建':False,'删除':False,'重命名':False,'二进制':False,'块':[],
        }

    def 收下():
        '当前节收成一个文件。没有路径就丢掉'
        if 当前 is None:
            return
        #路径取新侧，没有再用旧侧
        之前=去掉侧前缀(当前['旧'],'a/')
        之后=去掉侧前缀(当前['新'],'b/')
        路径=之后 if 之后 is not None else 之前
        if 路径 is None:
            return
        #创建、删除、重命名，其余算修改
        if 当前['创建'] or 之前 is None:
            状态='added'
        elif 当前['删除'] or 之后 is None:
            状态='deleted'
        elif 当前['重命名']:
            状态='renamed'
        else:
            状态='modified'
        #新增和删除按补丁行的加减号数
        新增=0
        删除=0
        for 差异块 in 当前['块']:
            for 行文本 in 差异块['lines']:
                if 行文本.startswith('+'):
                    新增=新增+1
                elif 行文本.startswith('-'):
                    删除=删除+1
        节表.append({
            'path':路径,
            'previousPath':之前 if 状态=='renamed' else None,
            'status':状态,
            'binary':当前['二进制'],
            'oversized':False,
            'untracked':False,
            'additions':新增,
            'deletions':删除,
            'hunks':当前['块'],
        })

    #diff 头开新节；块开始后再出现的 --- 先收当前节
    下标=0
    while 下标<len(差异行表):
        文本=差异行表[下标]
        if 文本.startswith('diff --git '):
            收下()
            当前=开节()
            左右=拆对比路径(文本[len('diff --git '):])
            if 左右 is not None:
                当前['旧']=左右[0]
                当前['新']=左右[1]
            下标=下标+1
            continue
        if 文本.startswith('--- ') and 当前 is not None and (len(当前['块'])>0 or 当前['旧来自头']):
            收下()
            当前=None
        if 当前 is None and (文本.startswith('--- ') or 文本.startswith('diff --git ')):
            当前=开节()
        if 当前 is None:
            下标=下标+1
            continue
        #模式、重命名、二进制和两侧路径写进当前节
        if 文本.startswith('new file mode '):
            当前['创建']=True
        elif 文本.startswith('deleted file mode '):
            当前['删除']=True
        elif 文本.startswith('rename from '):
            当前['重命名']=True
            当前['旧']=解开引号(文本[len('rename from '):])
        elif 文本.startswith('rename to '):
            当前['重命名']=True
            当前['新']=解开引号(文本[len('rename to '):])
        elif 文本.startswith('Binary files ') or 文本.startswith('GIT binary patch'):
            当前['二进制']=True
        elif 文本.startswith('--- '):
            当前['旧']=读取文件头路径(文本)
            当前['旧来自头']=True
        elif 文本.startswith('+++ '):
            当前['新']=读取文件头路径(文本)
            当前['新来自头']=True
        elif 文本.startswith('@@'):
            差异块,下标=读取差异块(差异行表,下标)
            if 差异块 is not None:
                当前['块'].append(差异块)
            continue
        下标=下标+1
    收下()
    return 节表


def 去掉侧前缀(路径名:str|None,前缀:str)->str|None:
    '去掉 a/ 或 b/。/dev/null 和缺席都是没有这一侧'
    if 路径名 is None or 路径名==空路径:
        return None
    if 路径名.startswith(前缀):
        return 路径名[len(前缀):]
    return 路径名


def 读取文件头路径(行文本:str)->str:
    '--- 或 +++ 后面的路径。制表符后是时间，引号按 Git 规则解开'
    路径体=行文本[4:]
    制表=路径体.find('\t')
    if 制表>=0:
        路径体=路径体[:制表]
    return 解开引号(路径体)


def 解开引号(文本:str)->str:
    '去掉成对引号，并解开反斜杠转义'
    if len(文本)>=2 and 文本[0]=='"' and 文本[-1]=='"':
        文本=文本[1:-1]
        字符列表=[]
        下标=0
        while 下标<len(文本):
            if 文本[下标]=='\\' and 下标+1<len(文本):
                字符列表.append(文本[下标+1])
                下标=下标+2
                continue
            字符列表.append(文本[下标])
            下标=下标+1
        return ''.join(字符列表)
    return 文本


def 读取路径记号(文本:str,起点:int)->tuple:
    '从对比头里读一个路径记号，引号路径读到配对引号'
    if 起点>=len(文本):
        return None,起点
    if 文本[起点]=='"':
        下标=起点+1
        while 下标<len(文本):
            if 文本[下标]=='\\' and 下标+1<len(文本):
                下标=下标+2
                continue
            if 文本[下标]=='"':
                return 解开引号(文本[起点:下标+1]),下标+1
            下标=下标+1
        return 解开引号(文本[起点:]),len(文本)
    空格=文本.find(' ',起点)
    if 空格<0:
        return 文本[起点:],len(文本)
    return 文本[起点:空格],空格


def 拆对比路径(文本:str)->tuple|None:
    'diff --git 后面的两侧路径'
    左侧路径,结束下标=读取路径记号(文本,0)
    if 左侧路径 is None:
        return None
    while 结束下标<len(文本) and 文本[结束下标]==' ':
        结束下标=结束下标+1
    右侧路径,结束下标=读取路径记号(文本,结束下标)
    if 右侧路径 is None:
        return None
    return 左侧路径,右侧路径


def 读取差异块(差异行表:list,下标:int)->tuple:
    '读一个 @@ 块和它的补丁行。下标停在块之后'
    匹配=块头.match(差异行表[下标])
    if 匹配 is None:
        return None,下标+1
    #头上省略的行数按 1；空范围的起点改到前一行
    旧起=int(匹配.group(1))
    旧数=1 if 匹配.group(2) is None else int(匹配.group(2))
    新起=int(匹配.group(3))
    新数=1 if 匹配.group(4) is None else int(匹配.group(4))
    if 旧数==0:
        旧起=旧起+1
    if 新数==0:
        新起=新起+1
    #补丁行收到下一块头或空行
    补丁行=[]
    新增数=0
    删除数=0
    下标=下标+1
    while 下标<len(差异行表):
        文本=差异行表[下标]
        if len(文本)==0:
            break
        记号=文本[0]
        if 记号 not in ('+','-',' ','\\'):
            break
        补丁行.append(文本)
        if 记号=='+':
            新增数=新增数+1
        elif 记号=='-':
            删除数=删除数+1
        elif 记号==' ':
            新增数=新增数+1
            删除数=删除数+1
        下标=下标+1
    #头上写了 1 行但正文没有加减，行数改回 0
    if 删除数==0 and 旧数==1:
        旧数=0
    if 新增数==0 and 新数==1:
        新数=0
    return {'oldStart':旧起,'oldLines':旧数,'newStart':新起,'newLines':新数,'lines':补丁行},下标
