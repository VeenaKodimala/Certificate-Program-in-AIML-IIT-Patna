import streamlit as st

st.title("My Streamlit Application")
st.header("_Streamlit_ is :blue[cool] :sunglasses:")
st.header("This is a header with a divider", divider="gray")

st.markdown("Hello People!!!")

st.markdown('''Hello People!!!  
Good Morning''')

## SLIDER WIDGET

age = st.slider("How old are you?", 0, 130, 25)

st.markdown(f'I am {age} years old')