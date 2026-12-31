'保留 shell 引号和命令分隔符，读出 GitHub CLI 点名的变更请求'
from __future__ import annotations
lazy import re

__all__=['引用工具']

取值选项=frozenset((
    '--json','--jq','-q','--template','-t','--title','--body','-b','--body-file','-F','--base','-B',
    '--add-assignee','--add-label','--add-project','--add-reviewer','--milestone','-m','--remove-assignee',
    '--remove-label','--remove-project','--remove-reviewer','--branch',
))
布尔选项=frozenset(('--comments','-c','--web','-w','--detach','-d','--force','-f','--recurse-submodules','--remove-milestone'))
分隔符=frozenset(('&&','||',';','|','|&','&'))
运算符表=('||','&&',';;','|&','<<<','<(','>>','>&','<&','|','&',';','(',')','<','>')
赋值规则=re.compile(r'^[A-Za-z_][A-Za-z\d_]*=',re.ASCII)
动态规则=re.compile(r'[\r\n`]|\$\(')
引号完整=re.compile(r'''^(?:[^'"\\]|\\.|'(?:[^']*)'|"(?:[^"\\]|\\.)*")*$''')
网页规则=re.compile(r'^(https?://[^\s/]+/[^\s/]+/[^\s/]+/pull/[1-9]\d*)(?:[/?#].*)?$',re.ASCII)
编号规则=re.compile(r'^[1-9]\d*$',re.ASCII)
仓库规则=re.compile(r'^(?:([a-z\d.-]+(?::\d+)?)/)?([a-z\d_-]+)/([a-z\d_.-]+)$',re.IGNORECASE|re.ASCII)
宿主规则=re.compile(r'^[a-z\d.-]+(?::\d+)?$',re.IGNORECASE|re.ASCII)
引用转义=re.compile(r"""([A-Za-z]:)?([#!"$&'()*,:;<=>?@\[\\\]^`{|}])""")


class 引用工具:
    '从 shell 命令读出 GitHub CLI 点名的变更请求'

    @staticmethod
    def 解析gh引用(命令:object)->list:
        """按命令顺序读出显式网址，或带 --repo/-R 的编号。
        展开、多行、替换和不支持的选项排除。未写明宿主的仓库只在单条简单命令上可查"""
        if not isinstance(命令,str) or 动态规则.search(命令) or 引号完整.fullmatch(命令) is None:
            return []
        try:
            记号=引用工具.拆壳词(命令)
        except RuntimeError:
            return []#未解析的 shell 词不能确定仓库
        复合=引用工具.含复合命令(记号)
        引用表=[]
        命令词=[]
        第一=True
        不支持=False
        def 刷出():
            '把当前简单命令收成一条引用'
            nonlocal 命令词,第一,不支持
            if not 不支持:
                引用=引用工具.引用于(命令词,第一 and not 复合)
                if 引用 is not None:
                    引用表.append(引用)
            命令词=[]
            第一=False
            不支持=False
        下标=0
        while 下标<len(记号):
            记号项=记号[下标]
            if isinstance(记号项,str):
                命令词.append(记号项)
            elif isinstance(记号项,dict) and 记号项.get('op') in 分隔符:
                刷出()
            elif isinstance(记号项,dict) and 记号项.get('op')=='>&' and len(命令词)>0 and 命令词[-1]=='2' and 下标+1<len(记号) and 记号[下标+1]=='1':
                命令词.pop()
                下标+=1
            else:
                不支持=True
            下标+=1
        刷出()
        return 引用表

    @staticmethod
    def 含复合命令(记号:list)->bool:
        '&&、||、;、&，以及不是接到 head、tail、cat 的管道，都会改掉后续命令的环境'
        下标=0
        while 下标<len(记号):
            记号项=记号[下标]
            if isinstance(记号项,dict) and 'op' in 记号项:
                运算符=记号项['op']
                if 运算符 in ('&&','||',';','&'):
                    return True
                if 运算符 in ('|','|&'):
                    下一个=记号[下标+1] if 下标+1<len(记号) else None
                    if not isinstance(下一个,str) or 下一个 not in ('head','tail','cat'):
                        return True
            下标+=1
        return False

    @staticmethod
    def 引用于(命令词:list,允许查找:bool)->dict|None:
        '从一条简单命令读出网址或只读查找命令。不是 gh pr view/edit/checkout 时返回 None'
        #先剥掉 env 赋值，不是 gh 就没有引用
        环境=[]
        可执行=1 if len(命令词)>0 and 命令词[0]=='env' else 0
        while 可执行<len(命令词) and 赋值规则.match(命令词[可执行]):
            环境.append(命令词[可执行])
            可执行+=1
        if 可执行>=len(命令词) or 命令词[可执行]!='gh':
            return None
        #扫参数：仓库、取值选项和位置参数
        仓库=None
        待取=None
        位置=[]
        for 参数 in 命令词[可执行+1:]:
            if 待取 is not None:
                if 待取=='repo':
                    仓库=参数
                待取=None
                continue
            if 参数=='--repo' or 参数=='-R':
                待取='repo'
            elif 参数.startswith('--repo='):
                仓库=参数[len('--repo='):]
            elif 参数.startswith('-R') and len(参数)>2:
                仓库=参数[2:]
            else:
                选项=参数.split('=',1)[0]
                if 选项 in 取值选项:
                    if '=' not in 参数:
                        待取='value'
                elif 选项 not in 布尔选项:
                    if 参数.startswith('-'):
                        return None
                    位置.append(参数)
        #必须是 gh pr view/edit/checkout；网址直接用，编号再拼宿主
        if 待取 is not None or len(位置)!=3:
            return None
        资源,操作,选择器=位置
        if 资源!='pr' or 操作 not in ('view','edit','checkout'):
            return None
        网页=网页规则.fullmatch(选择器)
        if 网页 is not None:
            return {'url':网页.group(1),'lookup':None}
        if 编号规则.fullmatch(选择器) is None or 仓库 is None:
            return None
        try:
            编号=int(选择器)
        except ValueError:
            return None
        仓库名=re.sub(r'^https?://','',仓库,count=1,flags=re.IGNORECASE)
        if 仓库名.endswith('.git'):
            仓库名=仓库名[:-4]
        匹配=仓库规则.fullmatch(仓库名)
        if 匹配 is None or 匹配.group(3) in ('.','..'):
            return None
        仓库宿主,所有者,名称=匹配.group(1),匹配.group(2),匹配.group(3)
        宿主=仓库宿主
        if 宿主 is None:
            for 环境项 in reversed(环境):
                if 环境项.startswith('GH_HOST='):
                    宿主=环境项[len('GH_HOST='):]
                    break
        if 宿主 is not None and 宿主规则.fullmatch(宿主):
            return {'url':'https://'+宿主+'/'+所有者+'/'+名称+'/pull/'+选择器,'lookup':None}
        查找=None
        if 允许查找:
            查找=引用工具.引用壳(['env',*环境,'gh','pr','view',选择器,'--repo',仓库,'--json','url'])
        return {'url':None,'lookup':查找}

    @staticmethod
    def 引用壳(命令词列表:list)->str:
        '按 shell-quote 的规则给查找命令加引号'
        结果=[]
        for 命令词 in 命令词列表:
            if re.search(r'["\s]',命令词) and "'" not in 命令词:
                结果.append("'"+命令词.replace('\\','\\\\').replace("'","\\'")+"'")
            elif re.search(r'''["'\s]''',命令词):
                结果.append('"'+re.sub(r'(["\\$`!])',r'\\\1',命令词)+'"')
            else:
                def 转义特殊(匹配:object)->str:
                    '盘符原样留下，其余特殊字符前加反斜杠'
                    盘符=匹配.group(1) or ''
                    return 盘符+'\\'+匹配.group(2)
                结果.append(引用转义.sub(转义特殊,命令词))
        return ' '.join(结果)

    @staticmethod
    def 拆壳词(命令:str)->list:
        '拆成词和运算符。未加引号的 $ 展开直接拒绝'
        长度=len(命令)
        下标=0
        记号=[]
        while 下标<长度:
            if 命令[下标] in ' \t':
                下标+=1
                continue
            运算符=引用工具.运算符起于(命令,下标)
            if 运算符 is not None:
                记号.append({'op':运算符})
                下标+=len(运算符)
                continue
            读出词,下标,种类=引用工具.读取词(命令,下标)
            if 种类=='动态':
                raise RuntimeError('dynamic shell word')
            if 种类=='通配':
                记号.append({'op':'glob'})
            else:
                记号.append(读出词)
        return 记号

    @staticmethod
    def 运算符起于(命令:str,下标:int)->str|None:
        '当前位置若是运算符则返回它'
        for 运算符 in 运算符表:
            if 命令.startswith(运算符,下标):
                return 运算符
        return None

    @staticmethod
    def 读取词(命令:str,下标:int)->tuple:
        '读一个词。单引号按字面，双引号里的 $ 仍算展开'
        #空白和运算符结束这个词
        长度=len(命令)
        片段=[]
        通配=False
        while 下标<长度:
            字符=命令[下标]
            if 字符 in ' \t':
                break
            if 引用工具.运算符起于(命令,下标) is not None:
                break
            #单引号按字面；双引号里和未加引号的 $ 都算展开
            if 字符=="'":
                下标+=1
                结束=命令.find("'",下标)
                if 结束<0:
                    raise RuntimeError('unclosed quote')
                片段.append(命令[下标:结束])
                下标=结束+1
                continue
            if 字符=='"':
                下标+=1
                while 下标<长度 and 命令[下标]!='"':
                    if 命令[下标]=='\\':
                        下标+=1
                        if 下标>=长度:
                            break
                        片段.append(命令[下标])
                        下标+=1
                        continue
                    if 命令[下标]=='$':
                        return '',下标,'动态'
                    片段.append(命令[下标])
                    下标+=1
                if 下标>=长度 or 命令[下标]!='"':
                    raise RuntimeError('unclosed quote')
                下标+=1
                continue
            if 字符=='\\':
                下标+=1
                if 下标<长度:
                    片段.append(命令[下标])
                    下标+=1
                continue
            if 字符=='$':
                return '',下标,'动态'
            if 字符 in '*?[':
                通配=True
            片段.append(字符)
            下标+=1
        种类='通配' if 通配 else '词'
        return ''.join(片段),下标,种类
