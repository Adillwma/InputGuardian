# -*- coding: utf-8 -*-
"""
Created on Tue Oct 19 22:12:47 2021

@author: Adill Al-Ashgar
"""
#%% InputGuardian Function
def InputGuardian (ip,tc=1,rl='none',rh='none',cdef='none'):
    """
    Input Guardian V1.1 - User Help File -\n
    Author - Adill Al-Ashgar\n
    ip = input, to test\n
    tc = test choice: #1 = int test, #2=fp numerical test, #3=Exact charecter guardian, only will pass charecters defined in string 'cdef'  (if function is not passed a value the default is #1, Integer test)\n
    rl = range choice for low end, range includes value of rl (if function is not passed a value the default is no range low test)\n
    rh = range choice for high end, range will include value of rh (if function is not passed a value the default is no range high test)\n
    cdef = defined list of charecters to accept if tc is set to mode 3, (NOTE, if using mode three, function must be passsed argument 'none' manually by user for 'rl' and 'rh')\n

    Function RETURNS variable, 'canpass' set to either 0 for input check failed, or 1 for input check passed
    """
    try:    
        if tc ==3:               #Performs defined charecter test (is input in defined charecter list)
            if ip in cdef:
                canpass=1
            else:
                canpass=0        #Result of failed input charecter check
        else:
            if tc == 1:          #Perform Integer test (is input an integer)
                ip=int(ip)
            elif tc ==2:         #Perform numerical test (is input a floating point number)
                ip=float(ip)


            if rl !='none':      #Perform range low test, (is input equal or greater than range low)
                if ip < rl:
                    raise ValueError('Input passed type check, failed low range check')   
            if rh !='none':      #Perform range high test, (is input less than or equal to range low)
                if ip > rh:
                    raise ValueError('Input passed type check, failed high range check')                                   
            canpass=1    

    except:                         #Result of failed input type & or range check
        canpass=0                    
        
    return (canpass,ip)

#%% Input assist funtion - usefull to clean up code which makes uses of many user inputs that all need to be checked for correct input
def InAssist(itext,em='Incorrect input',tc=1,back=0,rl='none',rh='none',cdef='none'):
    """
    Input Assistant V1.1 - User Help File -\n
    Author - Adill Al-Ashgar\n
    itext = Text displayed to user on input to prompt correct choice\n
    em = Error message to return to user on failed input\n
    tc = test choice #1 = int test, #2=fp numerical test, #3=Exact charecter guardian, only will pass charecters defined in string 'cdef'  (if function is not passed a value the default is #1, Integer test)\n
    back = 0 default, if set to #1 the code will return 'r' if user inputs 'r' allowing for while looping the input to allow the user to manually exit with 'r'
    rl = range choice for low end, range includes value of rl (if function is not passed a value the default is no range low test)\n
    rh = range choice for high end, range will include value of rh (if function is not passed a value the default is no range high test)\n
    cdef = defined list of charecters to accept if tc is set to mode 3, (NOTE, if using mode three, function must be passsed argument 'none' manually by user for 'rl' and 'rh'. Additionally do not use the variable 'r' if 'back' is enabled as it is assigned to the quit/return facility)\n
  
    

    Returns
    -------
    Error message to user on failed input check, otherwise program will continue having now defined the user input as variable chosen in function argument 'iv'
    the succesful user input
    """
    inputcheck=0
    while inputcheck ==0:
            Lout = input(itext)
            if back == 1 and Lout == 'r':
                guardreturn = [1,'r']
                inputcheck = guardreturn[0]
            else:
                guardreturn = InputGuardian(Lout,tc,rl,rh,cdef)
                inputcheck = guardreturn[0]
                if inputcheck == 0:
                    print(em)
    print("You selected",guardreturn[1]) 
    return (guardreturn[1])


#%% Examples of how to use inassist

menuchoice=InAssist("Select a menu option, 'a' ', 'b', 'c' or 'd'\n:","Input error, must select 'a' ', 'b', 'c' or 'd' ",3,0,'none','none',"abcdABCD")

y=InAssist("Input a value for the number of steps taken (positive integer greater than 0)\n:","Input error, time must be positive integer value greater than 0",1,0,1)

z=InAssist("Input a value for the displacment from the midpoint of the fall(numerical input)\n:","Input error, must be numerical input",2,0)

t=InAssist("Input a value for the time taken to fall in seconds(positive numerical input)\n:","Input error, must be a positive numerical input",2,0,1)


##Example of how to do a while loop that allows input to be repededly presented to the user untill they manually exit with 'r'
printchoice = 'none'
while printchoice != 'r':
    printchoice=InAssist("Input a printing option, 'a' ', 'b', 'c' or 'r' to exit\n:","Input error, must select 'a' ', 'b', 'c' or 'r' to exit ",3,1,'none','none',"abcABC")
    if printchoice != 'r':
        print("Do Something")
            

y=InAssist("Input a value for the number of steps taken (positive integer)\n:","Input error, time must be positive integer value",1,0,1)






#%% ####Example of how to use InputGuardian to protect an input if doiing it manually and not using inassist function####
inputcheck=0
while inputcheck ==0:
    userinput = input('input to validate, rename variable from userinput on use')
    guardreturn = InputGuardian(userinput,3,'none','none',"h")   #here is where input guardian settings must be defined 
    inputcheck = guardreturn[0]
    if inputcheck == 0:
        print("This is an error message, giving the user some feedback on correct inputs")
print("You selected",guardreturn[1]) 
x = (guardreturn[1])   #CHANGE X TO THE VARIABLE YOU WOULd LIKE TO CALL THE PROCESSED USERS INPUT, this variable is then the output of this block  


