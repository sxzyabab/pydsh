'每个远程端点为什么可以替分享查看者调用。默认拒绝，reader- 由策略决定'
from __future__ import annotations
import json
__all__=['查看者端点分类','查看者转发事件','列出读者策略端点','断言相同查看者动作']

def _登记端点分类(分类表:dict,分类:str,名字表:tuple):
    '按表的顺序写下这一类'
    for 名字 in 名字表:
        分类表[名字]=分类

查看者端点分类={}
_登记端点分类(查看者端点分类,'reader-global-read',(
    'llm/listConfigurableProviders','llm/listProviders','session/canOpenWorkspacePath','session/modelCatalog',
))
_登记端点分类(查看者端点分类,'reader-session-read',(
    'commands/list','fileUploads/upload','session/control','session/list','goals/get','session/attachment',
    'session/follow','session/page','session/projections','skills/list','session/events','session/observeEvent',
    'session/observeProjections','session/observeState','session/state','session/wait','toolResults/watch',
))
_登记端点分类(查看者端点分类,'reader-workspace-read',('workspace/follow',))
_登记端点分类(查看者端点分类,'reader-session-input',('session/prompt',))
_登记端点分类(查看者端点分类,'reader-fork',('session/fork',))
_登记端点分类(查看者端点分类,'reader-child-rename',('session/rename',))
查看者端点分类['remoteAccess/follow']='always-allowed'
_登记端点分类(查看者端点分类,'owner-only',(
    'account/ackBonusNotified','account/getBalance','account/getProfile','account/getState',
    'account/getUnnotifiedBonuses','account/hasRunningAccountTasks','account/signOut','account/startSignIn',
    'account/watch','account/watchExpiry','job/follow','job/kill','job/list','fileReferences/list',
    'session/create','session/initializeDefaultModel','session/openWorkspacePath','session/search',
    'session/selectModel','session/updateQueue','session/workspacePathApplications',
    'credentials/describe','credentials/set','credentials/unset',
    'settings/describe','settings/mutate','settings/openSettingsDocument','settings/replace','settings/update',
    'terminal/attach','terminal/close','terminal/create','terminal/environment','terminal/list','terminal/rename',
    'terminal/retain','terminal/shells','directoryPicker/createDirectory','directoryPicker/list','directoryPicker/pick',
    'workspace/archiveSession','workspace/create','workspace/delete','workspace/initializeDefault',
    'workspace/insertBefore','workspace/insertSessionBefore','workspace/pinSession','workspace/rename',
    'workspace/unarchiveSession','workspace/unpinSession',
    'workspaceFiles/changes','workspaceFiles/list','workspaceFiles/read','workspaceFiles/readBytes','workspaceFiles/stat',
    'pluginManager/cancelInstall','pluginManager/inspect','pluginManager/installBundle','pluginManager/listBundles',
    'pluginManager/listPlugins','pluginManager/listVersionExemptions','pluginManager/listVersions',
    'pluginManager/readBundleDetail','pluginManager/registries','pluginManager/removeBundle',
    'pluginManager/setBundleEnabled','pluginManager/setPluginEnabled','pluginManager/setVersionExemption',
    'pluginManager/updateBundle','pluginManager/waitForInstall',
    'pluginMarket/listIndexes','pluginMarket/readEntryDetail','pluginMarket/search','pluginMarket/setIndexes',
    'pluginRegistryProbe/fastest',
    'sessionReferenceResolver/candidates','officeToPdf/generation','officeToPdf/render',
    'speech/cancelPreparation','speech/catalog','speech/configure','speech/follow','speech/prepare','speech/transcribe',
    'claudeCodeMods/pressBand','claudeCodeMods/watchBand','cotTranslation/limits','cotTranslation/translate',
    'cuaAccess/applicationIcons','cuaAccess/applications','cuaAccess/enablePersistentPtc','cuaAccess/openSettings',
    'cuaAccess/ptcConfiguration','cuaAccess/requestPermission','cuaAccess/retryApproval','cuaAccess/revoke',
    'cuaAccess/systemStatus',
    'dynamicCordisRunner/getClientCode','dynamicCordisRunner/inventory','dynamicCordisRunner/invoke',
    'dynamicCordisRunner/reportClientGuardFailure','dynamicCordisRunner/reportRenderFailure',
    'dynamicCordisRunner/resolveInspectQuery','dynamicCordisRunner/resolveRequestRun','dynamicCordisRunner/runHostHalf',
    'dynamicCordisRunner/settleUserRun','dynamicCordisRunner/stopFromPanel','dynamicCordisRunner/syncInspectManifest',
    'dynamicCordisRunner/undefineFromPanel','sessionFeedback/record',
    'messageFeedback/delete','messageFeedback/list','messageFeedback/put',
    'goals/clear','goals/complete','goals/create','goals/edit','goals/pause','goals/resume','pluginInventory/list',
    'commands/execute','permissionPresets/catalog','userQuestions/answer','userQuestions/attachWait','llm/discoverModels',
    'agentPresets/list','agentPresets/read','agentPresets/select',
    'schedule/catalog','schedule/create','schedule/deliveryLimits','schedule/deleteInactive','schedule/edit',
    'schedule/history','schedule/list','schedule/run','schedule/view','subagents/interruptByParent','subagents/prompt',
    'liveshareShares/audit','liveshareShares/capabilities','liveshareShares/create','liveshareShares/identity',
    'liveshareShares/list','liveshareShares/relay','liveshareShares/setCapabilities','liveshareShares/setRelay',
    'liveshareShares/stop','liveshareShares/testPublish','liveshareShares/testRelay','liveshareShares/updatePermissions',
))

查看者转发事件=(
    'event:api-session/activity','event:api-session/added','event:api-session/error',
    'event:api-session/removed','event:api-session/status',
)

def 是读者类(候选:object)->bool:
    '策略自己决定的类都以 reader- 开头'
    return isinstance(候选,str) and 候选.startswith('reader-')

def 列出读者策略端点(分类:dict)->list:
    '表里 reader- 类的键，按写入顺序'
    return [端点名 for 端点名 in 分类 if 是读者类(分类[端点名])]

def 断言相同查看者动作(实际:object,预期:object,标签:str):
    '两边的动作必须一样。差了就在加载时失败'
    实际集=set(实际)
    预期集=set(预期)
    缺少=sorted(动作 for 动作 in 预期集 if 动作 not in 实际集)
    多余=sorted(动作 for 动作 in 实际集 if 动作 not in 预期集)
    if len(缺少)==0 and len(多余)==0:
        return
    raise TypeError(
        'liveshare：'+标签+' 必须列出完全相同的动作；缺少 '+json.dumps(缺少)
        +'; unexpected '+json.dumps(多余)
    )
