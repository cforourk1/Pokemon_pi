import os
import time
import requests 

# 17 original types from 151 - include modern types 
type_names = ["normal", "fire", "water", "electric", "grass", "ice",
              "fighting", "poison", "ground", "flying", "psychic",
              "bug", "rock", "ghost", "dragon", "steel", "fairy"]

# get the images 
for name in type_names:
    data = requests.get(f"https://pokeapi.co/api/v2/type/{name}").json()
 
  # get the lets go version 
    url = data["sprites"]["generation-vii"]["lets-go-pikachu-lets-go-eevee"]["name_icon"]

    #download pictures and save them 
    image = requests.get(url)
    with open(f"types/{name}.png", "wb") as f:
        f.write(image.content)
    print(f"Got {name}")
    time.sleep(0.5)
print("done")
