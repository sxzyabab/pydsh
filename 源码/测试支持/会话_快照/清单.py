from __future__ import annotations
lazy import os,re
lazy import yaml#只在解析快照清单时用
lazy from .异常 import 会话快照错误

__all__=['解析快照清单','写入当前会话夹具']#仅中文公开名

合法配置档=frozenset(['headless','sdk','acp','web'])
合法录制=frozenset(['live','authored'])
合法平台=frozenset(['posix','pwsh'])
合法权限=frozenset(['read-only','workspace-write','danger-full-access'])
合法会话格式覆盖=frozenset([
    'multi-hop','packed-row','retry-failure','shipped-profile','adjacent-migration','retired-tools',
])
名称模式=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\Z',re.ASCII)#kebab-case 名
环境名模式=re.compile(r'^[A-Z][A-Z0-9_]*\Z',re.ASCII)

def 写入当前会话夹具(清单:dict,模式:str)->bool:
    '一次运行是否为本场景写入当前写入器的 Session fixture'
    return 模式!='replay' and 'session' not in 清单 and 'sessionFormat' not in 清单#非回放且自有且无钉住历史
def 要求映射(值:object,标签:str)->dict:
    '值必须为映射'
    if not isinstance(值,dict):
        raise 会话快照错误(f'{标签} must be a mapping')
    return 值

def 精确键集(值:dict,允许:object,标签:str):
    '拒绝未知字段'
    未知=sorted(键 for 键 in 值 if 键 not in 允许)
    if 未知:
        raise 会话快照错误(f"{标签} has unknown field(s): {', '.join(未知)}")

def 要求名(值:object,标签:str)->str:
    '要求 lower-kebab-case 名'
    if not isinstance(值,str) or not 名称模式.match(值):
        raise 会话快照错误(f'{标签} must be a lower-kebab-case name')
    return 值

def 要求场景源(值:object,标签:str)->str:
    '要求 kebab 路径段'
    if not isinstance(值,str) or not all(名称模式.match(段) for 段 in 值.split('/')):
        raise 会话快照错误(f'{标签} 必须是小写短横线名称，或相对语料库的路径')
    return 值

def 要求正整数索引(值:object,标签:str)->list:
    '要求唯一正整数数组'
    if not isinstance(值,list) or any(not isinstance(项,int) or isinstance(项,bool) or 项<1 for 项 in 值) or len(set(值))!=len(值):
        raise 会话快照错误(f'{标签} 必须是互异正整数组成的数组')
    return list(值)

def 解析快照清单(源:str,路径:str='snapshot.yml')->dict:
    '解析一份 snapshot.yml，不接纳未知字段'
    try:
        解析=yaml.safe_load(源)
    except yaml.YAMLError as 错误:
        raise 会话快照错误(f'session-snapshot: {os.path.basename(路径)}: YAML 非法: {错误}')
    try:
        #版本、场景、配置档、组合和录制先定下来
        根=要求映射(解析,'manifest')
        精确键集(根,[
            'version','scenario','profile','composition','recording','header','replay',
            'platform','permission','environment','workspace','input','session','sessionFormat',
        ],'manifest')
        if 根.get('version')!=1:
            raise 会话快照错误('manifest.version 必须等于 1')
        场景=None if 'scenario' not in 根 else 要求名(根['scenario'],'manifest.scenario')
        if not isinstance(根.get('profile'),str) or 根['profile'] not in 合法配置档:
            raise 会话快照错误('manifest.profile 必须是 headless、sdk、acp 或 web')
        组合=None if 'composition' not in 根 else 要求名(根['composition'],'manifest.composition')
        录制=None
        if 根.get('recording') is not None:
            if not isinstance(根['recording'],str) or 根['recording'] not in 合法录制:
                raise 会话快照错误('manifest.recording 必须是 live 或 authored')
            录制=根['recording']
        #头可以钉住，并带提示词、工具模式和变更计数
        头=None
        if 根.get('header') is not None:
            值=要求映射(根['header'],'manifest.header')
            精确键集(值,['class','pin','systemPromptSource','toolSchemasSource','childSystemPrompts','childToolSchemas','changes','promptChanges'],'manifest.header')
            if 值.get('pin') is not None and 值['pin'] is not True:
                raise 会话快照错误('manifest.header.pin 若出现必须等于 true')
            for 字段 in ('changes','promptChanges'):
                if 值.get(字段) is not None and (not isinstance(值[字段],int) or isinstance(值[字段],bool) or 值[字段]<0):
                    raise 会话快照错误(f'manifest.header.{字段} must be a non-negative integer')
            头={'class':要求名(值['class'],'manifest.header.class')}
            if 值.get('pin') is True:
                头['pin']=True
            if 值.get('systemPromptSource') is not None:
                头['systemPromptSource']=要求场景源(值['systemPromptSource'],'manifest.header.systemPromptSource')
            if 值.get('toolSchemasSource') is not None:
                头['toolSchemasSource']=要求场景源(值['toolSchemasSource'],'manifest.header.toolSchemasSource')
            if 值.get('childSystemPrompts') is not None:
                头['childSystemPrompts']=要求正整数索引(值['childSystemPrompts'],'manifest.header.childSystemPrompts')
            if 值.get('childToolSchemas') is not None:
                头['childToolSchemas']=要求正整数索引(值['childToolSchemas'],'manifest.header.childToolSchemas')
            if 值.get('changes') is not None:
                头['changes']=int(值['changes'])
            if 值.get('promptChanges') is not None:
                头['promptChanges']=int(值['promptChanges'])
        #回放、平台、权限和环境只收约定值
        回放=None
        if 根.get('replay') is not None:
            值=要求映射(根['replay'],'manifest.replay')
            精确键集(值,['override'],'manifest.replay')
            if 值.get('override') is not True:
                raise 会话快照错误('manifest.replay.override 必须等于 true')
            回放={'override':True}
        平台=None
        if 根.get('platform') is not None:
            if not isinstance(根['platform'],str) or 根['platform'] not in 合法平台:
                raise 会话快照错误('manifest.platform 必须是 posix 或 pwsh')
            平台=根['platform']
        权限=None
        if 根.get('permission') is not None:
            if not isinstance(根['permission'],str) or 根['permission'] not in 合法权限:
                raise 会话快照错误('manifest.permission 必须是 read-only、workspace-write 或 danger-full-access')
            权限=根['permission']
        环境=None
        if 根.get('environment') is not None:
            值=要求映射(根['environment'],'manifest.environment')
            if any(not 环境名模式.match(键) or not isinstance(项,str) for 键,项 in 值.items()):
                raise 会话快照错误('manifest.environment 必须把大写环境名映射到字符串')
            环境=dict(值)
        #工作区和输入至少要有一项，附件 id 必须唯一
        工作区=None
        if 根.get('workspace') is not None:
            值=要求映射(根['workspace'],'manifest.workspace')
            精确键集(值,['setup','final','parent'],'manifest.workspace')
            if 值.get('final') is not None and 值['final'] is not True:
                raise 会话快照错误('manifest.workspace.final 若出现必须等于 true')
            if 值.get('parent') is not None and 值['parent']!='outside-temp':
                raise 会话快照错误('manifest.workspace.parent 必须是 outside-temp')
            工作区={}
            if 值.get('setup') is not None:
                工作区['setup']=要求名(值['setup'],'manifest.workspace.setup')
            if 值.get('final') is True:
                工作区['final']=True
            if 值.get('parent')=='outside-temp':
                工作区['parent']='outside-temp'
            if len(工作区)==0:
                raise 会话快照错误('manifest.workspace 不能为空')
        输入=None
        if 根.get('input') is not None:
            值=要求映射(根['input'],'manifest.input')
            精确键集(值,['task','attachments'],'manifest.input')
            if 值.get('task') is not None and (not isinstance(值['task'],str) or 值['task'].strip()==''):
                raise 会话快照错误('manifest.input.task 若出现必须是非空字符串')
            附件列表=None
            if 值.get('attachments') is not None:
                if not isinstance(值['attachments'],list) or len(值['attachments'])==0:
                    raise 会话快照错误('manifest.input.attachments 必须是非空数组')
                附件列表=[]
                for 索引,项 in enumerate(值['attachments']):
                    附件=要求映射(项,f'manifest.input.attachments[{索引}]')
                    精确键集(附件,['id','mediaType','data'],f'manifest.input.attachments[{索引}]')
                    if not isinstance(附件.get('id'),str) or not 附件['id'].startswith('sha256:'):
                        raise 会话快照错误(f'manifest.input.attachments[{索引}].id 必须以 sha256: 开头')
                    if not isinstance(附件.get('mediaType'),str) or '/' not in 附件['mediaType']:
                        raise 会话快照错误(f'manifest.input.attachments[{索引}].mediaType must be a MIME type')
                    if not isinstance(附件.get('data'),str) or 附件['data']=='':
                        raise 会话快照错误(f'manifest.input.attachments[{索引}].data 必须是非空 base64')
                    附件列表.append({'id':附件['id'],'mediaType':附件['mediaType'],'data':附件['data']})
                if len({项['id'] for 项 in 附件列表})!=len(附件列表):
                    raise 会话快照错误('manifest.input.attachments 的 id 必须唯一')
            if 'task' not in 值 and 附件列表 is None:
                raise 会话快照错误('manifest.input 必须声明 task 或 attachments')
            输入={}
            if 值.get('task') is not None:
                输入['task']=值['task']
            if 附件列表 is not None:
                输入['attachments']=附件列表
        #自有会话才能钉会话格式，借来的会话不能钉
        会话=None
        if 根.get('session') is not None:
            值=要求映射(根['session'],'manifest.session')
            精确键集(值,['source'],'manifest.session')
            if not isinstance(值.get('source'),str) or 值['source'].strip()=='':
                raise 会话快照错误('manifest.session.source 必须是非空字符串')
            if os.path.isabs(值['source']) or '\\' in 值['source'] or '\0' in 值['source']:
                raise 会话快照错误('manifest.session.source 必须是相对 POSIX 路径')
            会话={'source':值['source']}
        会话格式=None
        if 根.get('sessionFormat') is not None:
            值=要求映射(根['sessionFormat'],'manifest.sessionFormat')
            精确键集(值,['version','coverage'],'manifest.sessionFormat')
            if not isinstance(值.get('version'),int) or isinstance(值['version'],bool) or 值['version']<0:
                raise 会话快照错误('manifest.sessionFormat.version 必须是非负整数')
            覆盖=值.get('coverage')
            if (not isinstance(覆盖,list) or len(覆盖)==0
                or any(not isinstance(项,str) or 项 not in 合法会话格式覆盖 for 项 in 覆盖)
                or len(set(覆盖))!=len(覆盖)):
                raise 会话快照错误(
                    'manifest.sessionFormat.coverage 必须是由受支持覆盖名组成的非空且互异的数组',
                )
            if 会话 is not None:#借用方不可钉历史
                raise 会话快照错误('仅当场景拥有自己的 Session 夹具时才允许 manifest.sessionFormat')
            会话格式={'version':int(值['version']),'coverage':list(覆盖)}
        #有值的字段才写进清单
        结果={'version':1,'profile':根['profile']}
        if 场景 is not None:
            结果['scenario']=场景
        if 组合 is not None:
            结果['composition']=组合
        if 录制 is not None:
            结果['recording']=录制
        if 头 is not None:
            结果['header']=头
        if 回放 is not None:
            结果['replay']=回放
        if 平台 is not None:
            结果['platform']=平台
        if 权限 is not None:
            结果['permission']=权限
        if 环境 is not None:
            结果['environment']=环境
        if 工作区 is not None:
            结果['workspace']=工作区
        if 输入 is not None:
            结果['input']=输入
        if 会话 is not None:
            结果['session']=会话
        if 会话格式 is not None:
            结果['sessionFormat']=会话格式
        return 结果
    except Exception as 错误:
        #任何校验失败都带上清单文件名再抛
        消息=错误.args[0] if 错误.args else str(错误)
        raise 会话快照错误(f'session-snapshot: {os.path.basename(路径)}: {消息}') from 错误
