'侧栏官方标志和名称。外层不生成盒子，画稿在基础组件里'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 鱼形画稿,默认尺寸#官方鱼形
lazy from ..ui_基础界面组件 import 字标画稿#字标，可去掉左侧的鱼

__all__=['官方品牌标志','官方品牌名称']


class 官方品牌标志(span):
    '按宿主请求的边长画出侧栏里的鲸鱼标志'
    不占布局={'display':'contents'}#不生成盒子，侧栏按里面的鱼排

    def __init__(自身,边长像素:int|float=默认尺寸):
        '边长像素交给鱼标按比例画'
        super().__init__({},鱼形画稿(边长像素),样式=自身.不占布局)


class 官方品牌名称(span):
    '侧栏里的官方名称，不含单独成槽的那只鱼'
    不占布局={'display':'contents'}#不生成盒子，侧栏按里面的字标排

    def __init__(自身):
        '高度走字标缺省'
        super().__init__({},字标画稿(含标=False),样式=自身.不占布局)#鱼在标志槽，字标不能再画
