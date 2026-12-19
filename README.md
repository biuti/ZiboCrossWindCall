# ZiboCrossWindCall

> [!NOTE]
> features of this plugin are included in new [**ZiboEnhanceTools**](https://github.com/biuti/ZiboEnhanceTools) and therefore this plugin is now archived.

python script for XPPython3 in X-Plane 12, calls cross wind component during approaches using Zibo B738X or LU B737 series

## Features

- Pilot Not Flying will call the crosswind component as soon as the aircraft is configured (gears down, flap 15), if it is more than 6 knots. The call will be repeated once autopilot is disconnected, only if the component has changed more than 3 knots from previous call.

## How to use

It works only with **Zibo B737-800 modified** and **LevelUp B737NG series**.\
The plugin uses the aircraft path to recognize the aircraft, so _B737-800X_ or _LevelUp_ need to be present in the path.For example:
```
- x-plane 12
    - Aircraft
        - Zibo
            - B737-800X
        - LevelUp
            - 737NG Series V2
```

## Requirements

- MacOS 10.14, Windows 7 and Linux kernel 4.0 and above
- X-Plane 12.4 and above (not tested with previous versions, may work)
- pbuckner's [XPPython3 plugin **4.6.0 or above**](https://xppython3.readthedocs.io/en/latest/index.html) (tested using version 4.8.0)
- [Zibo B737-800 Modified](https://forums.x-plane.org/index.php?/forums/forum/384-zibo-b738-800-modified/) for X-Plane 12 **ver. 4.05** and above (**may be compatible with some previous versions**) or [LevelUp B737NG Series](https://forum.thresholdx.net/files/file/3865-levelup-737ng-series/) for X-Plane 12 **ver. U1 and U2**

> [!NOTE]
> **(*) Latest XPPython3 [plugin version (4.3.0 and above)](https://xppython3.readthedocs.io/en/latest/index.html) will contain all python needed libraries, so it won't be necessary to install Python on the machine anymore. Read carefully XPPython3 plugin documentation**

> [!IMPORTANT]
> **ZiboCrossWindCall requires XPPython3 version 4.6.0 or above!\
If you wish to keep using previous versions (you really shouldn't), use previous versions**

## Installation

Just copy or move the file _PI_ZiboCrossWindCall.py_ to the folder:

    X-Plane/Resources/plugins/PythonPlugins/