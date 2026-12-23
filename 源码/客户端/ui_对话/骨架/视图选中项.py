'没有存下的偏好时，回落到已登记的聊天视图'
from __future__ import annotations

__all__=['默认视图标识','轨迹视图标识','视图选中工具']

默认视图标识='chat'
轨迹视图标识='trajectory'


class 视图选中工具:
    '已登记视图页签里的选择。页签是槽位载荷，按 id 与 label 读'

    @staticmethod
    def 解析活动视图(页签列:list,选中标识:object)->dict|None:
        '先用存下的视图，没有再选聊天。两者都没登记则没有结果'
        选中=None
        if 选中标识 is not None:
            for 页 in 页签列:
                if 页['id']==选中标识:
                    选中=页
                    break
        if 选中 is not None:
            return 选中
        for 页 in 页签列:
            if 页['id']==默认视图标识:
                return 页
        return None

