import { useState } from "react";
import axios from "axios";


function Feedback(){

const [form,setForm]=useState({

message:"",
rating:""

});


const handleChange=(e)=>{

setForm({

...form,

[e.target.name]:e.target.value

});

};



const submitFeedback=async()=>{


try{


const response = await axios.post(

"http://127.0.0.1:5000/feedback",

{

...form,

user_id: localStorage.getItem("user_id")

}

);


alert(response.data.message);


}


catch(error){

console.log(error);

alert("Feedback submission failed");

}


};



return(

<div>


<h1>
Patient Feedback
</h1>



<textarea

name="message"

placeholder="Write your feedback"

onChange={handleChange}

/>


<br/><br/>


<input

name="rating"

type="number"

min="1"

max="5"

placeholder="Rating 1-5"

onChange={handleChange}

/>


<br/><br/>


<button onClick={submitFeedback}>

Submit Feedback

</button>


</div>

);


}


export default Feedback;