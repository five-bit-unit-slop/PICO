# kopieer naar config.py, de mqtt-login komt normaal via discovery bij de dmz
mqtt_server = "" # terugval als discovery niks vindt
mqtt_username = "" # alleen nodig als de dmz geen login meestuurt
mqtt_password = ""

# welke sensoren eraan hangen: "pir", "ldr" en/of "button"
sensoren = ["pir", "ldr", "button"]
