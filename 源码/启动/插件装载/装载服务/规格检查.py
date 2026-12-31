'安装规格在安装前的检查与拒绝'
from __future__ import annotations
lazy import os,re,json,subprocess
lazy from ....子进程.子进程 import 父环境工具
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 换字段
lazy from ....基础设施.通用工具 import 重载运算符
lazy from ...app启动 import 读取配置清单
lazy from ..安装流程.安装规格 import 安装规格
lazy from ..安装流程.安装失败 import 安装失败工具
lazy from ..注册表与操作.注册表 import 注册表计划工具,归因失败工具
lazy from ..注册表与操作.操作 import 配置档解释器工具,注册表参数工具,清单字段工具
lazy from ...app启动.配置档.插件声明 import 插件入口点组,组合包入口点组
lazy from ..异常 import 非法安装规格错误,注册表错误
lazy from .查询面 import 装载错误工具

__all__=['终端色码','检查结果工具','拒绝检查工具','声明了插件']

终端色码=re.compile(r'\x1b\[[0-9;]*m',re.ASCII)#pip 色码
版本行=re.compile(r'Available versions:\s*(.+)$',re.ASCII)

@数据类(frozen=True)
class 规格检查结果:
    '一次安装前检查。拒绝与接受的栏不同，缺席的不组回'
    状态:str
    种类:object=None
    组合包:object=None
    注册表:object=None
    名称:object=None
    带名称:bool=False
    版本:object=None
    带版本:bool=False
    描述:object=None
    带描述:bool=False
    主机:object=None
    带主机:bool=False
    问题:object=None
    理由:object=None
    问过注册表:object=None
    带问过注册表:bool=False

    def 组字典(自身)->dict:
        '交给别的包前按原键组回。缺席的栏不写'
        if 自身.状态=='refused':
            结果={'status':'refused','problem':自身.问题,'reason':自身.理由}
            if 自身.带问过注册表:
                结果['registries']=自身.问过注册表
            return 结果
        结果={'status':自身.状态,'kind':自身.种类,'bundle':自身.组合包,'registry':自身.注册表}
        if 自身.带名称:
            结果['name']=自身.名称
        if 自身.带版本:
            结果['version']=自身.版本
        if 自身.带描述:
            结果['description']=自身.描述
        if 自身.带主机:
            结果['host']=自身.主机
        return 结果

    @重载运算符('|')
    def 补(自身,补丁:dict)->规格检查结果:
        '按字典改字段并返回新结果；值栏出现时自动补上对应的带字栏'
        更新=dict(补丁)
        for 栏 in ('名称','版本','描述','主机','问过注册表'):
            标记='带'+栏
            if 栏 in 更新 and 标记 not in 更新:
                更新[标记]=True
        return 换字段(自身,**更新)

class 检查结果工具:
    '从清单构造检查结果'
    @staticmethod
    def 从清单构造检查结果(种类:str,清单:object,注册表:object)->规格检查结果:
        '发行版元数据所说：身份、一句话、是否组合包'
        组合包=False
        名称=None
        版本=None
        描述=None
        if isinstance(清单,dict):
            名称=清单字段工具.读取字符串字段(清单,'name')
            版本=清单字段工具.读取字符串字段(清单,'version')
            描述=清单字段工具.读取字符串字段(清单,'description')
            组合包=清单.get('bundle') is True
        return 规格检查结果(
            'accepted',种类,组合包,注册表,
            名称,名称 is not None,
            版本,版本 is not None,
            描述,描述 is not None and 描述!='',
        )

class 拒绝检查工具:
    '拼出一次拒绝检查'
    @staticmethod
    def 构造拒绝检查(问题:str,理由:str)->规格检查结果:
        '拼出一次拒绝检查'
        return 规格检查结果('refused',问题=问题,理由=理由)

class 入口组工具:
    'pyproject 入口点组声明'
    @staticmethod
    def 声明了入口组(解析:dict,组名:str)->bool:
        'pyproject.toml 的 [project.entry-points] 里该组是否非空'
        项目=解析.get('project')
        if not isinstance(项目,dict):
            return False
        入口段=项目.get('entry-points')
        if not isinstance(入口段,dict):
            return False
        组段=入口段.get(组名)
        return isinstance(组段,dict) and len(组段)>0

    @staticmethod
    def 声明了插件(解析:dict)->bool:
        'pyproject.toml 是否在 pydsh.plugin 入口点组里声明了插件模块'
        return 入口组工具.声明了入口组(解析,插件入口点组)

def 声明了插件(解析:object)->bool:
    '一份 pyproject 解析结果是否声明了插件模块。给装载服务与界面共用'
    return isinstance(解析,dict) and 入口组工具.声明了插件(解析)

class _规格检查:
    '装载服务的安装前规格检查'

    def 检查规格(自身,规格:str,选项:dict|None=None,信号:object=None)->dict:
        '安装前读出规格指向什么'
        #非法规格直接拒绝，并收集配置档、依赖和安装供给里已有的包名
        if 选项 is None:
            选项={}
        try:
            解析=规格 >> 安装规格
        except 非法安装规格错误 as 错误:
            return 拒绝检查工具.构造拒绝检查('invalid-spec',错误.reason).组字典()
        清单=读取配置清单('pydsh',自身.配置档['dir'])
        现有包名=set(list(清单.组合包)+list(清单.依赖.keys()))
        计划=注册表计划工具.注册表计划(选项.get('registry'),自身.列出注册表())
        注册表=计划[0]
        种类=解析.种类
        #git 直接接受；压缩包和路径必须存在，路径还要是未安装的组合包
        if 种类=='git':
            return 规格检查结果(
                'accepted','git',None,注册表,
                主机=解析.主机,带主机=解析.带主机,
            ).组字典()
        if 种类=='tarball':
            路径=解析.路径 if 解析.带路径 else None
            if 路径 is not None and not os.path.exists(路径):
                return 拒绝检查工具.构造拒绝检查('not-a-package','压缩包不存在').组字典()
            return 规格检查结果(
                'accepted','tarball',None,注册表,
                主机=解析.主机,带主机=解析.带主机,
            ).组字典()
        if 种类=='path':
            if not os.path.exists(解析.路径):
                return 拒绝检查工具.构造拒绝检查('not-a-package','路径不存在').组字典()
            清单=自身.读本地包清单(解析.路径)
            检查=检查结果工具.从清单构造检查结果('path',清单,注册表)
            if not 检查.带名称:
                return 拒绝检查工具.构造拒绝检查('not-a-package','该目录没有可读的 pyproject.toml 包名').组字典()
            if 检查.名称 in 现有包名:
                return 拒绝检查工具.构造拒绝检查('already-installed',检查.名称+' 已安装').组字典()
            if not 检查.组合包:
                return 拒绝检查工具.构造拒绝检查('not-a-bundle',检查.名称+' 未声明 pydsh.bundle').组字典()
            if not 自身.声明了插件(清单):
                return 拒绝检查工具.构造拒绝检查('not-a-package',检查.名称+' 未声明任何 '+插件入口点组+' 插件模块').组字典()
            return 检查.组字典()
        #注册表按计划逐个问；失败还能怪注册表就换下一个，拒绝时带上问过的表
        if 种类=='registry':
            if 解析.名称 in 现有包名:
                return 拒绝检查工具.构造拒绝检查('already-installed',解析.名称+' 已安装').组字典()
            问过的注册表=[]
            def 带表拒绝(问题:str,理由:str)->dict:
                '拒绝并带上问过的注册表'
                拒绝=拒绝检查工具.构造拒绝检查(问题,理由) | {'问过注册表':list(问过的注册表)}
                return 拒绝.组字典()
            for 当前 in 计划:
                问过的注册表.append(当前)
                包管理=自身.配置档.get('packageManager') or {'command':自身.包管理命令}
                查看选项=dict(包管理)
                查看选项['timeoutMs']=自身.检查超时毫秒
                查看选项['registry']=当前
                if 信号 is not None:
                    查看选项['signal']=信号
                目录=自身.配置档['dir']
                规格文本=规格.strip()
                选项=查看选项
                命令=选项.get('command') or 配置档解释器工具.配置档解释器(目录)
                前缀=list(选项.get('args') or ['-m','pip'])
                环境=父环境工具.擦洗父环境()
                if 选项.get('env') is not None:
                    环境.update(选项['env'])
                注册表=选项.get('registry') if 'registry' in 选项 else None
                try:
                    完成=subprocess.run(
                        [命令]+前缀+['index','versions',规格文本,'--no-color']+注册表参数工具.注册表参数(注册表),
                        cwd=目录,
                        env=环境,
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    超时=False
                    退出码=完成.returncode
                    标准输出=完成.stdout or ''
                    标准错误=完成.stderr or ''
                    原因=None
                except FileNotFoundError as 错误:
                    超时=False
                    退出码=None
                    标准输出=''
                    标准错误=''
                    原因=错误
                查看={'exitCode':退出码,'stdout':标准输出,'stderr':标准错误,'timedOut':超时}
                if 原因 is not None:
                    查看['cause']=原因
                印刷=终端色码.sub('',(查看.get('stdout') or '')).strip()
                if 查看.get('exitCode')!=0 or 'cause' in 查看 or 查看.get('timedOut'):
                    印刷错误=''
                    for 行 in (印刷 or '').split('\n'):
                        修剪=行.strip()
                        if 修剪.startswith('ERROR:') or 修剪.startswith('error:'):
                            印刷错误=修剪
                            break
                    日志='\n'.join([片段 for 片段 in ((查看.get('stderr') or '').strip(),印刷错误,(装载错误工具.读取错误消息(查看['cause']) if 'cause' in 查看 else '')) if 片段])
                    事实={'log':日志,'timedOut':bool(查看.get('timedOut'))}
                    if 'cause' in 查看:
                        事实['cause']=查看['cause']
                    失败种=安装失败工具.分类安装失败(事实)
                    if len(问过的注册表)<len(计划) and 归因失败工具.归因失败(失败种,日志,解析)=='registry':
                        continue
                    理由=(f'pip index 超时，毫秒 {自身.检查超时毫秒}') if 查看.get('timedOut') else (日志 or 印刷 or (f'pip index 退出码 {查看.get("exitCode")}'))
                    if 失败种 in ('not-found','no-matching-version'):
                        return 带表拒绝('not-found',理由)
                    if 失败种 in ('network','timeout'):
                        return 带表拒绝('network',理由)
                    return 带表拒绝('unknown',理由)
                匹配=版本行.search(印刷 or '')
                if 匹配 is None:
                    最新=None
                else:
                    候选=匹配.group(1).split(',')
                    if len(候选)==0:
                        最新=None
                    else:
                        首=候选[0].strip().split(' ')[0]
                        最新=首 if 首!='' else None
                if 最新 is None:
                    return 带表拒绝('not-found','pip index 没有返回任何版本')
                检查=自身.读注册表包清单(解析.名称,最新,当前,查看选项)
                if 检查 is None:
                    return 带表拒绝('not-found',解析.名称+' 在索引源里没有可安装的发行版')
                return 检查.组字典()
        raise 注册表错误('不可达的安装规格种类')

    @staticmethod
    def 读本地包清单(目录:str)->dict|None:
        '读本地目录的 pyproject.toml，收成与检查结果同形的字典'
        import tomllib
        路径=os.path.join(目录,'pyproject.toml')
        try:
            文件=open(路径,'rb')
            try:
                解析=tomllib.loads(文件.read().decode('utf-8'))
            finally:
                文件.close()
        except (OSError,UnicodeDecodeError,tomllib.TOMLDecodeError):
            return None
        项目=解析.get('project')
        if not isinstance(项目,dict):
            return None
        名称=项目.get('name')
        if not isinstance(名称,str) or 名称.strip()=='':
            return None
        结果={'name':名称}
        版本=项目.get('version')
        if isinstance(版本,str):
            结果['version']=版本
        描述=项目.get('description')
        if isinstance(描述,str) and 描述.strip()!='':
            结果['description']=描述
        #组合包与插件声明都在 entry point 里，本地目录可以直接读
        if 入口组工具.声明了入口组(解析,组合包入口点组):
            结果['bundle']=True
        if 入口组工具.声明了插件(解析):
            结果['plugins']=True
        return 结果

    @staticmethod
    def 读注册表包清单(名称:str,版本:str,注册表:object,选项:dict)->规格检查结果|None:
        '经 PyPI JSON 接口读该发行版的元数据。读不到则没有'
        import urllib.request,urllib.error
        基础=注册表 if isinstance(注册表,str) else 'https://pypi.org/'
        根=基础.rstrip('/')
        if 根.endswith('/simple'):
            根=根[:-len('/simple')]
        网址=根+'/pypi/'+名称+'/'+版本+'/json'
        try:
            请求=urllib.request.Request(网址,headers={'accept':'application/json'})
            响应=urllib.request.urlopen(请求,timeout=选项.get('timeoutMs',20000)/1000.0)
        except urllib.error.HTTPError as 错误:
            if 错误.code==404:
                return None
            raise 注册表错误('PyPI 元数据请求失败 HTTP '+str(错误.code))
        except Exception as 错误:
            raise 注册表错误('PyPI 元数据请求失败：'+str(错误))
        try:
            正文=响应.read()
        finally:
            响应.close()
        try:
            解析=json.loads(正文.decode('utf-8'))
        except (UnicodeDecodeError,json.JSONDecodeError) as 错误:
            raise 注册表错误('PyPI 元数据不是合法 JSON：'+str(错误))
        信息=解析.get('info') if isinstance(解析,dict) else None
        if not isinstance(信息,dict):
            return None
        清单={'name':信息.get('name'),'version':信息.get('version')}
        摘要=信息.get('summary')
        if isinstance(摘要,str) and 摘要.strip()!='':
            清单['description']=摘要
        #索引不携带 entry point，组合包声明要装完才能读到。
        #这里只能报可安装，组合包身份由装完后的 读取组合包补丁声明 定。
        return 检查结果工具.从清单构造检查结果('registry',清单,注册表)
