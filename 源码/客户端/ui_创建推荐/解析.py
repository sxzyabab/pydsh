'创建卡片详情与已记录数据的校验'
from __future__ import annotations

__all__=['槽位','应用结果','解析详情','解析数据']

槽位=('sidebar-right','page','sidebar-left')
应用结果=('applied','restart-required','overridden','failed','cancelled')


def 解析详情(详情值:object)->dict|None:
    'slot 必须是三个预设之一。initialContent 可缺'
    if not isinstance(详情值,dict) or 详情值.get('slot') not in 槽位:
        return None
    if 'initialContent' in 详情值 and 详情值['initialContent'] is not None and not isinstance(详情值['initialContent'],str):
        return None
    return 详情值


def 解析数据(结果值:object)->dict|None:
    '已记录的位置、自定义说明、包名和应用结果'
    if not isinstance(结果值,dict) or 结果值.get('slot') not in 槽位:
        return None
    if 'customLocation' in 结果值 and 结果值['customLocation'] is not None and not isinstance(结果值['customLocation'],str):
        return None
    if 'bundleName' in 结果值 and 结果值['bundleName'] is not None and not isinstance(结果值['bundleName'],str):
        return None
    if 'application' in 结果值 and 结果值['application'] is not None and 结果值['application'] not in 应用结果:
        return None
    return 结果值
