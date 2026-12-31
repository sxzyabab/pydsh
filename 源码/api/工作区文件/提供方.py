'file 协议提供方：工作区文件元数据作为结果帧'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.工作区路径 import 文件地址工具
lazy from .异常 import 远程错误
lazy from .远程 import 工作区文件远程工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .变更供给 import 变更供给 as 变更供给类

__all__=['创建文件资源提供方']


def 创建文件资源提供方(上下文:上下文,变更供给:变更供给类)->dict:
    '在本树 workspaceFiles 和变更供给上建造 file 提供方。失败是 ok 为假的帧，不往外抛'
    def 打开(地址:str,选项:object):
        '产出元数据帧。地址不是会话文件时先交一帧失败再结束'
        解析=文件地址工具.解析文件地址(地址)
        if 解析 is None:
            yield {'ok':False,'error':远程错误(
                'workspace-file/unsupported-address',
                地址+' is not a dsh-resource://file/session/<sessionId>/<path> or dsh-resource://file/absolute/<path> address',
                {'address':地址},
            )}
            return
        if 解析['scope']!='session':
            yield {'ok':False,'error':远程错误(
                'workspace-file/unknown-workspace',
                地址+' requires a dsh-resource://file/session/<sessionId>/<path> address',
                {'address':地址},
            )}
            return
        会话标识=解析['sessionId']
        路径=解析['path']#原样交给宿主
        通告=变更供给.跟随(会话标识,路径,None)#stat 返回前的变更也排队

        try:
            #确认前跟随者已经结束，只读一次
            if not 通告.就绪():
                结果=工作区文件远程工具.读取文件状态(上下文,会话标识,路径,None)
                yield 结果
                return
            首次=工作区文件远程工具.读取文件状态(上下文,会话标识,路径,None)
            当前=None
            if 首次['ok']:
                通告.绑定(首次['value']['absolutePath'])
                当前=首次['value']
                yield {'ok':True,'value':当前}
            else:#第一帧失败也不结束流
                yield 首次
            #版本未变或仍缺失时跳过，失败则清空后再等下一次写入
            for 通知 in 通告:
                if 当前 is None:
                    if 通知['kind']=='absent':
                        continue
                elif 通知['kind']=='changed':
                    if 通知['version']==当前['version']:
                        continue
                再次=工作区文件远程工具.读取文件状态(上下文,会话标识,路径,None)
                if not 再次['ok']:
                    当前=None
                    yield 再次
                    continue
                通告.绑定(再次['value']['absolutePath'])#路径可能变
                当前=再次['value']
                yield {'ok':True,'value':当前}
        finally:#读取结束也要注销
            通告.拆除()

    return {'protocol':'file','open':打开}#交给 resources.登记
