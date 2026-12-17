# zig-sim-camera-controller
A camera controller for blender that uses ZIG SIM, an app for Android and IOS devices. 

<img width="150" height="112" alt="VID_20261217_163119_485-ezgif com-video-to-gif-converter(1)" src="https://github.com/user-attachments/assets/2b492699-2391-471a-8cff-35e8c8b14f0b" />

# What is this?
This add-on for blender can get the data from ZIG SIM and make an object (or most commonly) the camera. It can work on many older devices including an iphone 6s which I used for testing the add-on.

# How do I install it? 
- Grab ZIG SIM (not the pro version) from [the app store (iOS 13.0 or later)](https://apps.apple.com/us/app/zig-sim/id1112909974) or [the play store (Android 5.0 (Lollipop, API 21) or higher)](https://play.google.com/store/apps/details?id=com.onetoten.app.zig_sim&hl=en_IE)
- Download [blender](https://blender.org) with hopefully any version but not below 2.93 LTS
- Download this [addon as a ZIP](https://github.com/betelguesestudios/zig-sim-camera-controller/archive/refs/heads/main.zip)
- In blender, open a new project (or an existing one)
- Press Edit > Preferences
<img width="378" height="454" alt="image" src="https://github.com/user-attachments/assets/b75d2321-29be-4581-b429-75bdc1a0148b" />

- Go to the addons tab
<img width="216" height="540" alt="image" src="https://github.com/user-attachments/assets/84506853-187f-49fe-9867-5a38d4c164ec" />

- Press install at the top
<img width="695" height="53" alt="image" src="https://github.com/user-attachments/assets/7ce672fc-630b-45c9-bc15-55e4446bb360" />

- Select the ZIP file that you downloaded from this repo
- Press "Install Add-on"
- Check the box next to the addon to activate it

<img width="806" height="53" alt="image" src="https://github.com/user-attachments/assets/be7eda96-95aa-4064-be2b-3567465bf31d" />

- Close the preferences window, then in your project window drag this little arrow out of the side

<img width="1115" height="552" alt="image" src="https://github.com/user-attachments/assets/45226af5-9511-456d-ae2b-a61cd7f1e78a" />

- Press the ZIG SIM button to open the menu

<img width="528" height="738" alt="image" src="https://github.com/user-attachments/assets/1925b6d7-2415-41c4-a28b-fede446f8b92" />

- Now open ZIG SIM on your phone
- In the Sensor menu, click on Acceleration and Quaternion to enable them (⚠️THIS IS IMPORTANT⚠️)
- Now go to the Setting menu
- Make your settings like mine except change the IP address to the one in the ZIG SIM camera addon

<img width="750" height="1334" alt="IMG_0160" src="https://github.com/user-attachments/assets/6fbca83d-7b96-4bbc-b499-cfbce341b74d" />

change your ip to this

<img width="528" height="700" alt="image" src="https://github.com/user-attachments/assets/92cc61c8-4754-4f4e-add2-6d86303f11d2" />

- You can match up the UDP port with the app but I'd only do it if there's multiple people on your network for some reason but the default on the blender addon should be the default on the ZIG SIM app on your phone
- Now go into the Start menu on the ZIG SIM app, and in the blender addon press "Start"
- Hopefully, if you did everything right and selected what object you want to move, it should work and should move with your phone's rotation!

# Recording
If you want to record, press space to start the animation, make sure Start has been pressed in the addon, and the keyframes won't show up until you've pressed space again to stop the animation and if you want to play back the animation make sure you've pressed the Stop button in the addon so it doesn't record over itself

# Movement
The "Move with acceleration" feature is still really buggy and I cannot figure out how to make it work. If anyone has any ideas, please let me know in an issue or make a pull request. I think I might have to add the acceleration on instead of setting it. idk

# Issues

If you have any issues feel free to make a [github issue](https://github.com/betelguesestudios/zig-sim-camera-controller/issues)

# Pull Requests

Please please please pretty please contribute to this code by making a [pull request](https://github.com/betelguesestudios/zig-sim-camera-controller/pulls)
