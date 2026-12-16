'本文件对应上游 types.ts。上游这里是纯类型声明，Python 没有可运行的对应物；只保留各处共用的超时与路由缺省值'
__all__=[#仅中文公开名
    '默认配置档名','默认初始化超时毫秒','默认关闭超时毫秒','默认流结束宽限毫秒',
    '默认终止确认宽限毫秒','默认提供方','默认模型',
]#公开面结束

默认配置档名='sdk'#上游 HarnessClientOptions.profile 的缺省
默认初始化超时毫秒=10000#上游 launch.ts 的 DEFAULT_INITIALIZE_TIMEOUT_MS，握手必须有界
默认关闭超时毫秒=1000#close 里协议 shutdown 交换的上限
默认流结束宽限毫秒=6000#关标准输入后等运行时自己收尾的上限，上游同值
默认终止确认宽限毫秒=3000#温和与强制终止之后等退出边缘的上限，上游同值
默认提供方='deepseek-official'#上游 DeepSeekHarnessOptions.provider 的缺省
默认模型='deepseek-v4-flash'#上游 DeepSeekHarnessOptions.model 的缺省
