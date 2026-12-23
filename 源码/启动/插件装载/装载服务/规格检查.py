'安装规格在安装前的检查与拒绝'
from __future__ import annotations
import os,re,json
from dataclasses import dataclass as 数据类
from dataclasses import replace as 换字段
from ....基础设施.通用工具 import 重载运算符
from ...app启动 import 读取配置清单
from ..安装流程.安装规格 import 安装规格
from ..安装流程.安装失败 import 分类安装失败
from ..注册表与操作.注册表 import 注册表计划,归因失败
from ..注册表与操作.操作 import 查看配置档包,读取字符串字段
from ..异常 import 非法安装规格错误,注册表错误
from .查询面 import 读取错误消息

__all__=['终端色码','从清单构造检查结果','合成印刷错误','构造拒绝检查']

终端色码=re.compile(r'\x1b\[[0-9;]*m',re.ASCII)#pnpm 色码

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

def 从清单构造检查结果(种类:str,清单:object,注册表:object)->规格检查结果:
    '包清单所说：身份、一句话、是否组合包'
    声明=None
    if isinstance(清单,dict) and isinstance(清单.get('dsh'),dict):
        声明=清单.get('dsh')
    组合包=声明 is not None and isinstance(声明.get('bundle'),dict)
    名称=读取字符串字段(清单,'name')
    版本=读取字符串字段(清单,'version')
    描述=读取字符串字段(清单,'description')
    return 规格检查结果(
        'accepted',种类,组合包,注册表,
        名称,名称 is not None,
        版本,版本 is not None,
        描述,描述 is not None and 描述!='',
    )

def 合成印刷错误(印刷:object)->str:
    'pnpm 印在 stdout 的 {error:{code,message}} 合成一行'
    try:
        解析=json.loads(印刷 or 'null')
    except Exception:
        return ''
    错误=解析.get('error') if isinstance(解析,dict) else None
    if not isinstance(错误,dict):
        return ''
    错误片段=[片段 for 片段 in (错误.get('code'),错误.get('message')) if isinstance(片段,str)]
    return '  '.join(错误片段)

def 构造拒绝检查(问题:str,理由:str)->规格检查结果:
    '拼出一次拒绝检查'
    return 规格检查结果('refused',问题=问题,理由=理由)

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
            return 构造拒绝检查('invalid-spec',错误.reason).组字典()
        清单=读取配置清单('dsh',自身.配置档['dir'])
        安装文件=open(自身.配置档['installAnchor'],'r',encoding='utf-8')
        try:
            安装清单=json.loads(安装文件.read())
        finally:
            安装文件.close()
        现有包名=set(list(((清单.get('dsh') or {}).get('profile') or {}).get('bundles') or [])+list((清单.get('dependencies') or {}).keys())+list((安装清单.get('dependencies') or {}).keys()))
        计划=注册表计划(选项.get('registry'),自身.列出注册表())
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
                return 构造拒绝检查('not-a-package','压缩包不存在').组字典()
            return 规格检查结果(
                'accepted','tarball',None,注册表,
                主机=解析.主机,带主机=解析.带主机,
            ).组字典()
        if 种类=='path':
            if not os.path.exists(解析.路径):
                return 构造拒绝检查('not-a-package','路径不存在').组字典()
            try:
                包文件=open(os.path.join(解析.路径,'package.json'),'r',encoding='utf-8')
                try:
                    读出=json.loads(包文件.read())
                finally:
                    包文件.close()
            except Exception as 错误:
                return 构造拒绝检查('not-a-package','该路径没有可读的 package.json: '+读取错误消息(错误)).组字典()
            检查=从清单构造检查结果('path',读出,注册表)
            if not 检查.带名称:
                return 构造拒绝检查('not-a-package','package.json 没有包名').组字典()
            if 检查.名称 in 现有包名:
                return 构造拒绝检查('already-installed',检查.名称+' 已安装').组字典()
            if not 检查.组合包:
                return 构造拒绝检查('not-a-bundle',检查.名称+' 未声明 dsh.bundle').组字典()
            return 检查.组字典()
        #注册表按计划逐个 view；失败还能怪注册表就换下一个，拒绝时带上问过的表
        if 种类=='registry':
            if 解析.名称 in 现有包名:
                return 构造拒绝检查('already-installed',解析.名称+' 已安装').组字典()
            问过的注册表=[]
            def 带表拒绝(问题:str,理由:str)->dict:
                '拒绝并带上问过的注册表'
                拒绝=构造拒绝检查(问题,理由) | {'问过注册表':list(问过的注册表)}
                return 拒绝.组字典()
            for 当前 in 计划:
                问过的注册表.append(当前)
                包管理=自身.配置档.get('packageManager') or {'command':自身.包管理命令}
                查看选项=dict(包管理)
                查看选项['timeoutMs']=自身.检查超时毫秒
                查看选项['registry']=当前
                if 信号 is not None:
                    查看选项['signal']=信号
                查看=查看配置档包(自身.配置档['dir'],规格.strip(),查看选项)
                印刷=终端色码.sub('',(查看.get('stdout') or '')).strip()
                if 查看.get('exitCode')!=0 or 'cause' in 查看 or 查看.get('timedOut'):
                    日志='\n'.join([片段 for 片段 in ((查看.get('stderr') or '').strip(),合成印刷错误(印刷),(读取错误消息(查看['cause']) if 'cause' in 查看 else '')) if 片段])
                    事实={'log':日志,'timedOut':bool(查看.get('timedOut'))}
                    if 'cause' in 查看:
                        事实['cause']=查看['cause']
                    失败种=分类安装失败(事实)
                    if len(问过的注册表)<len(计划) and 归因失败(失败种,日志,解析)=='registry':
                        continue
                    理由=(f'pnpm view 超时，毫秒 {自身.检查超时毫秒}') if 查看.get('timedOut') else (日志 or 印刷 or (f'pnpm view 退出码 {查看.get("exitCode")}'))
                    if 失败种 in ('not-found','no-matching-version'):
                        return 带表拒绝('not-found',理由)
                    if 失败种 in ('network','timeout'):
                        return 带表拒绝('network',理由)
                    return 带表拒绝('unknown',理由)
                try:
                    原文=印刷 or 'null'
                    答复=json.loads(原文)
                except Exception as 错误:
                    return 带表拒绝('unknown','无法阅读 pnpm view 输出: '+读取错误消息(错误))
                最新=答复[-1] if isinstance(答复,list) else 答复
                if not isinstance(最新,dict) or 最新 is None:
                    return 带表拒绝('unknown','pnpm view 没有返回包')
                检查=从清单构造检查结果('registry',最新,当前)
                if not 检查.带名称:
                    命名=检查 | {'名称':解析.名称}
                else:
                    命名=检查
                if not 命名.组合包:
                    return 带表拒绝('not-a-bundle',命名.名称+' 未声明 dsh.bundle')
                return 命名.组字典()
        raise 注册表错误('不可达的安装规格种类')
