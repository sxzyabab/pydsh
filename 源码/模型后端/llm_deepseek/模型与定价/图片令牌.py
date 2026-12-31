'DeepSeek 视觉 token 记账：按公布的 v41 配置原样移植'
from __future__ import annotations
lazy from math import floor,sqrt,trunc
lazy from dataclasses import dataclass as 数据类
lazy from ....附件.附件 import 请求投影工具,投影尺寸

__all__=['深求请求图尺寸','深求图片令牌']

补丁边=14
降采样比=3
最大图令牌=1024
最小像素=544*544
单元边=补丁边*降采样比

@数据类(frozen=True)
class 缩放网格:
    '一次缩放后的网格、像素边与该网格的视觉 token'
    网格高:int
    网格宽:int
    最佳高:int
    最佳宽:int
    令牌数:int

    @staticmethod
    def 向零整除(被除数:int|float,除数:int|float)->int:
        '向零取整除法'
        return floor(被除数/除数)

    @staticmethod
    def 向上整除(被除数:int|float,除数:int|float)->int:
        '向上取整除法'
        return floor((被除数+除数-1)/除数)

    @staticmethod
    def 计算令牌(网格高:int,网格宽:int)->int:
        '一行一带分隔，外加两个成帧 token'
        return 网格高*(网格宽+1)+2

    @staticmethod
    def 格数(填充边长:int)->int:
        '一条已填充像素轴上的 token 格数'
        return 缩放网格.向上整除(缩放网格.向零整除(填充边长,补丁边),降采样比)

    @classmethod
    def 从像素边(类,最佳高:int,最佳宽:int)->缩放网格:
        '由填充后的像素边算出网格与该网格的令牌数'
        网格高=类.格数(最佳高)
        网格宽=类.格数(最佳宽)
        return 类(网格高,网格宽,最佳高,最佳宽,类.计算令牌(网格高,网格宽))

    @classmethod
    def 求解(类,图高:int,图宽:int,预算:int)->缩放网格:
        '在预算内求解保比例的最大网格'
        纵横=图高/图宽
        理想宽=sqrt((预算-2)/纵横+0.25)-0.5
        理想高=理想宽*纵横
        if 理想宽<1:
            解宽=1
            解高=类.向零整除(预算-2,解宽+1)
            最佳宽=解宽*单元边
            最佳高=解高*单元边
        elif 理想高<1:
            解高=1
            解宽=类.向零整除(预算-2,解高)-1
            最佳宽=解宽*单元边
            最佳高=解高*单元边
        else:
            解宽=trunc(理想宽)
            解高=trunc(理想高)
            比例=min(解宽*单元边/图宽,解高*单元边/图高)
            最佳宽=trunc(图宽*比例/补丁边)*补丁边
            最佳高=trunc(图高*比例/补丁边)*补丁边
        return 类.从像素边(最佳高,最佳宽)

    @classmethod
    def 投影(类,图高:int,图宽:int,填充高:int,填充宽:int)->缩放网格:
        '把已填充像素投影到预算内最大网格'
        直接=类.从像素边(填充高,填充宽)
        if 直接.令牌数<=最大图令牌:
            return 直接
        求解=类.求解(图高,图宽,最大图令牌)
        if 求解.令牌数>最大图令牌:
            raise RuntimeError('deepseek 图片令牌: 无网格能放入 '+str(图宽)+'x'+str(图高)+' 的 token 预算')
        return 求解

    @classmethod
    def 缩放一次(类,图宽:int,图高:int)->缩放网格:
        '一次缩放-填充-投影'
        缩放宽=图宽
        缩放高=图高
        像素=缩放宽*缩放高
        if 像素<最小像素 and 像素>0:
            比例=sqrt(最小像素/像素)
            缩放宽=trunc(缩放宽*比例)
            缩放高=trunc(缩放高*比例)
        填充宽=类.向上整除(缩放宽,补丁边)*补丁边
        填充高=类.向上整除(缩放高,补丁边)*补丁边
        return 类.投影(缩放高,缩放宽,填充高,填充宽)

def 深求请求图尺寸(图宽:int,图高:int)->投影尺寸:
    'Harness 发出的尺寸，使提供方保留整图。小图不放大'
    填充宽=缩放网格.向上整除(图宽,补丁边)*补丁边
    填充高=缩放网格.向上整除(图高,补丁边)*补丁边
    if 缩放网格.计算令牌(缩放网格.格数(填充高),缩放网格.格数(填充宽))<=最大图令牌:
        return 投影尺寸(图宽,图高)
    求解=缩放网格.求解(图高,图宽,最大图令牌)
    长边=求解.最佳宽 if 图宽>=图高 else 求解.最佳高
    return 请求投影工具.长边尺寸(图宽,图高,长边)

def 深求图片令牌(图宽:int,图高:int)->int:
    '给定请求图尺寸时 DeepSeek 收取的视觉 token，至多 1024'
    结果=缩放网格.缩放一次(图宽,图高)
    迭代=1
    while 迭代<10:
        下一=缩放网格.缩放一次(结果.最佳宽,结果.最佳高)
        if 下一==结果:
            return 结果.令牌数
        结果=下一
        迭代+=1
    raise RuntimeError('deepseek 图片令牌: 缩放未收敛于 '+str(图宽)+'x'+str(图高))
