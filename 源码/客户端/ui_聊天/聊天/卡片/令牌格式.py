'''令牌数量的显示格式。纯函数，不碰页面也不持有状态'''
from __future__ import annotations
lazy import math

__all__=['令牌格式']


class 令牌格式:
    '令牌数量的紧凑与精确显示，以及缓存命中百分比'
    @staticmethod
    def 缩放显示(候选:int|float)->str:
        '百以上取整，否则留一位小数'
        if 候选>=100:
            return str(round(候选))
        return str(round(候选*10)/10)

    @staticmethod
    def 格式化令牌(值:int|float)->str:
        '紧凑格式：517 / 12.2千 / 517千 / 1.2百万'
        if 值<1000:
            return str(值)
        if 值<1000000:
            return f'{令牌格式.缩放显示(值/1000)}千'
        return f'{令牌格式.缩放显示(值/1000000)}百万'

    @staticmethod
    def 格式化精确令牌(值:object)->str:
        '按三位分组，不做四舍五入'
        数字=str(值)
        组列表=[]
        尾=len(数字)
        while 尾>0:
            组列表.insert(0,数字[max(0,尾-3):尾])
            尾-=3
        if len(组列表)==1:
            return 组列表[0]
        return ','.join(组列表)

    @staticmethod
    def 舍入百分单位(缓存读:int|float,分母:int|float,小数位:int)->int:
        '把百分比换成整数单位，正平局向上'
        单位每百分=1 if 小数位==0 else 10
        刻度=单位每百分*100
        双刻度=刻度*2
        主商=分母//双刻度
        余数=分母%双刻度
        下=0
        上=刻度
        while 下<上:
            候选=(下+上+1)//2
            因子=候选*2-1
            阈值=因子*主商+math.ceil(因子*余数/双刻度)
            if 缓存读>=阈值:
                下=候选
            else:
                上=候选-1
        return 下

    @staticmethod
    def 显示百分单位(单位:int,小数位:int)->str:
        '整数或一位小数'
        if 小数位==0:
            return str(单位)
        整=单位//10
        十分=单位%10
        if 十分==0:
            return str(整)
        return f'{整}.{十分}'

    @staticmethod
    def 格式化缓存命中百分比(缓存读:int|float,提示令牌:int|float,小数位:int=0)->str|None:
        '不会把部分命中舍入成 100%。没有提示令牌时返回 None'
        if 提示令牌==0:
            return None
        未命中=提示令牌-缓存读
        if 未命中==0:
            return '100'
        舍入单位=令牌格式.舍入百分单位(缓存读,提示令牌,小数位)
        满分=100 if 小数位==0 else 1000
        if 舍入单位<满分:
            return 令牌格式.显示百分单位(舍入单位,小数位)
        位数=1
        双间隙=未命中*200
        十位商=提示令牌//10
        while 双间隙<=十位商:
            双间隙*=10
            位数+=1
        个位=提示令牌%10
        损失=5
        for 候 in range(1,5):
            因子=候*2+1
            阈值=因子*十位商+(因子*个位)//10
            if 双间隙<=阈值:
                损失=候
                break
        return '99.'+'9'*(位数-1)+str(10-损失)
