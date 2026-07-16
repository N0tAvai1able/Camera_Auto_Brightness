# Camera Auto Brightness
A simple auto brightness tool for windows computers that do not have regular auto brightness

it uses the camera at intervals to calculate a suitable brightness and set the screen brightness to the calculated percentage. you can set the intensity values at which the brightness will be 100% and at which brightness will be 0%.

to reduce battery usage the of the device (as camera is pretty battery intensive) the program only accesses the camera once every few seconds for a very small duration and then stops accessing it. Furthermore, the amount of time between each camera access is doubled if the program detects that the brightness is not being significantly changed, the access frequency slows down to once every minute to maximize battery savings while in a stable brightness environment.


made by using gemini and a few braincells of mine out of a total of 10.
